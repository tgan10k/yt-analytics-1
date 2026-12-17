"""Fetch YouTube data and load it into raw BigQuery tables.

Each ingestion function fetches data for a specific YouTube resource 
and uses an ingestion buffer to write batches to 
the corresponding BigQuery table.
"""

import logging
from typing import Sequence
from datetime import datetime, timezone
from google.cloud.bigquery.table import Row

from etl.utils import get_raw_table_name
from etl.ingest_buffer import IngestionBuffer, BigQueryLoader
from etl.youtube_client import YoutubeClient, SKIP_REASONS
from etl.chartmetric_client import ChartMetricClient
from etl.bigquery_client import BigqueryClient


logger = logging.getLogger(__name__)


def ingest_raw_yt_artist_chart(
    cm_client: ChartMetricClient,
    bq_client: BigqueryClient
) -> None:
    """Fetch a YouTube top artist chart and load it into BigQuery.

    Args:
        cm_client: Chart Metric client used to fetch the top artist chart.
        bq_client: BigQuery client used to load the raw rows.
    """

    buffer = IngestionBuffer(
        BigQueryLoader(
            bq_client,
            get_raw_table_name("artist_chart")
        ),
        max_rows = 100,
        max_bytes = 8* 1024 * 1024
    )
    row = cm_client.fetch_yt_artist_chart()
    if row is None:
        logger.error("Failed to fetch artist chart")
        raise
    row["ingested_at"] = datetime.now(timezone.utc).isoformat()
    buffer.add(row)
    buffer.flush()


def ingest_raw_artist_map(
    cm_client: ChartMetricClient,
    bq_client: BigqueryClient,
    artist_ids : Sequence,
) -> None:
    """Fetch a Artist ID Map and load it into BigQuery.

    Args:
        cm_client: Chart Metric client used to fetch the top artist chart.
        bq_client: BigQuery client used to load the raw rows.
        artist_ids: Chart Metric Artist IDs.
    """

    buffer = IngestionBuffer(
        BigQueryLoader(
            bq_client,
            get_raw_table_name("artist_map")
        ),
        max_rows = 100,
        max_bytes = 8* 1024 * 1024
    )
    for artist_id in artist_ids:
        row = cm_client.fetch_artist_map(artist_id)
        if row is None:
            continue
        row["ingested_at"] = datetime.now(timezone.utc).isoformat()
        buffer.add(row)
    buffer.flush()


def ingest_raw_music_chart(
    yt_client: YoutubeClient,
    bq_client: BigqueryClient, 
    music_chart_id: str
) -> None:
    """Fetch a YouTube top 100 music chart playlist and load it into BigQuery.

    Args:
        yt_client: YouTube client used to fetch the playlist items.
        bq_client: BigQuery client used to load the raw rows.
        music_chart_id: YouTube playlist ID for the top 100 music chart.
    """

    buffer = IngestionBuffer(
        BigQueryLoader(
            bq_client,
            get_raw_table_name("music_chart")
        ),
        max_rows = 100,
        max_bytes = 8* 1024 * 1024
    )
    response = yt_client.fetch_playlist_video(music_chart_id, needs_initial_sync = True)
    for row in response:
        if row is None:
            logger.error("Failed to fetch music chart")
            raise
        row["ingested_at"] = datetime.now(timezone.utc).isoformat()
        buffer.add(row)
    buffer.flush()


def ingest_raw_upload(
    yt_client: YoutubeClient,
    bq_client: BigqueryClient,
    upload_data: Sequence[Row]
) -> None:
    """Fetch videos from upload playlist of active channels and load it into BigQuery

    Args:
        yt_client: YouTube client used to fetch the playlist items
        bq_client: BigQuery client used to load the raw rows
        upload_data: Data for upload playlist
            upload_id: Youtube upload playlist ID of active channel to fetch videos
            needs_initial_sync: Whether this is the first ingestion for this upload playlist need initial sync
    """

    buffer = IngestionBuffer(
        BigQueryLoader(
            bq_client,
            get_raw_table_name("init_video")
        ),
        max_rows = 100,
        max_bytes = 8* 1024 * 1024
    )

    for playlist_data in upload_data:
        response = yt_client.fetch_playlist_video(
            playlist_data.upload_id, 
            needs_initial_sync = playlist_data.needs_initial_sync, 
            skip_reasons=SKIP_REASONS["upload_playlist"]
        )
    
        for row in response:
            if row is None:
                continue
            row["ingested_at"] = datetime.now(timezone.utc).isoformat()
            buffer.add(row)

        if playlist_data.needs_initial_sync:
            buffer.flush()
    
    buffer.flush()


def ingest_raw_thread(
    yt_client: YoutubeClient,
    bq_client: BigqueryClient, 
    video_data: Sequence[Row]
) -> None:
    """Fetch thread from a video and load it into BigQuery
    
    Args:
        yt_client: YouTube client used to fetch the playlist items
        bq_client: BigQuery client used to load the raw rows
        upload_data: Data for video
            video_id: YouTube video ID for which to fetch comment threads
            total_threads: Number of comment threads to fetch
    """
    buffer = IngestionBuffer(
        BigQueryLoader(
            bq_client,
            get_raw_table_name("comment")
        ),
        max_rows = 100,
        max_bytes = 8* 1024 * 1024
    )
    for data in video_data:
        response = yt_client.fetch_thread(
            data.video_id, 
            total_threads = data.latest_comments, 
            order="time", 
            skip_reasons=SKIP_REASONS["thread"]
        )

        for row in response:
            if row is None:
                continue
            row["ingested_at"] = datetime.now(timezone.utc).isoformat()
            buffer.add(row)

        if data.needs_initial_sync:
            relv_response = yt_client.fetch_thread(
                data.video_id, 
                total_threads = data.relv_comments, 
                order="relevance", 
                skip_reasons=SKIP_REASONS["thread"]
            )
            
            for row in relv_response:
                if row is None:
                    continue
                row["ingested_at"] = datetime.now(timezone.utc).isoformat()
                buffer.add(row)

            buffer.flush()
    
    buffer.flush()


def ingest_raw_channel(
    yt_client: YoutubeClient,
    bq_client: BigqueryClient, 
    active_channel_ids: Sequence[str],
    *,
    max_results: int = 50
) -> None:
    """Fetch active YouTube channel data and load it into BigQuery

    Args:
        yt_client: YouTube client used to fetch channel data
        bq_client: BigQuery client used to load the raw responses
        active_channel_ids: YouTube IDs of the active channels to fetch
        max_results: Maximum number of channel IDs per request and the
            result limit passed to the YouTube client. Defaults to 50
    """
    buffer = IngestionBuffer(
        BigQueryLoader(
            bq_client,
            get_raw_table_name("channel")
        ),
        max_rows = 100,
        max_bytes = 8* 1024 * 1024
    )
    cnt = len(active_channel_ids)
    for i in range(0, cnt, max_results):
        row = yt_client.fetch_channel(
            ",".join(active_channel_ids[i: min(cnt, i + max_results)]),
            max_results = max_results
        )
        if row is None:
            continue
        row["ingested_at"] = datetime.now(timezone.utc).isoformat()
        buffer.add(row)

    buffer.flush()


def ingest_raw_video(
    yt_client: YoutubeClient,
    bq_client: BigqueryClient, 
    video_ids: Sequence[str],
    *,
    max_results: int = 50
) -> None:
    """Fetch YouTube video data and load it into BigQuery
    
    Args:
        yt_client: YouTube client used to fetch video data
        bq_client: BigQuery client used to load the raw responses
        video_ids: YouTube IDs of the active channels' videos to fetch
        max_results: Maximum number of videos IDs per request and the
            result limit passed to the YouTube client. Defaults to 50
    """
    buffer = IngestionBuffer(
        BigQueryLoader(
            bq_client,
            get_raw_table_name("video")
        ),
        max_rows = 100,
        max_bytes = 8* 1024 * 1024
    )
    cnt = len(video_ids)
    for i in range(0, cnt, max_results):
        row = yt_client.fetch_video(
            ",".join(video_ids[i: min(cnt, i + max_results)]),
            max_results = max_results
        )
        if row is None:
            continue
        row["ingested_at"] = datetime.now(timezone.utc).isoformat()
        buffer.add(row)

    buffer.flush()


# def ingest_raw_comment(
#     yt_client: YoutubeClient,
#     bq_client: BigqueryClient, 
#     comment_ids: Sequence[str],
#     *,
#     max_results: int = 50
# ) -> None:
#     """Fetch YouTube comment data and load it into BigQuery
    
#     Args:
#         yt_client: YouTube client used to fetch comment data
#         bq_client: BigQuery client used to load the raw responses
#         comment_ids: YouTube IDs of the targeted comments to fetch
#         max_results: Maximum number of comment IDs per request and the
#             result limit passed to the YouTube client. Defaults to 50
#     """
#     buffer = IngestionBuffer(
#         BigQueryLoader(
#             bq_client,
#             get_raw_table_name("comment")
#         ),
#         max_rows = 100,
#         max_bytes = 8* 1024 * 1024
#     )
#     cnt = len(comment_ids)
#     for i in range(0, cnt, max_results):
#         row = yt_client.fetch_comment(
#             ",".join(comment_ids[i: min(cnt, i + max_results)]),
#             max_results = max_results
#         )
#         row["ingested_at"] = datetime.now(timezone.utc).isoformat()
#         buffer.add(row)

#     buffer.flush()