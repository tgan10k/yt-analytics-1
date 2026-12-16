import logging
from datetime import datetime, timezone
from pathlib import PosixPath
from collections.abc import Sequence
from google.cloud.bigquery.table import Row

from etl.bigquery_client import BigqueryClient


logger = logging.getLogger(__name__)


def get_unmaped_artist_ids(
    bq_client: BigqueryClient,
    sql_dir: PosixPath
) -> Sequence[str]:
    """Look up Unmapped Artists in BigQuery.

    Args:
        bq_client: BigQuery client used to run the lookup.
        sql_dir: Directory containing the lookup SQL file.

    Returns:
        The IDs of Unmapped Artists.
    """

    return [
        row.chart_metric_id
        for row in bq_client.query_from_file(sql_dir/"get_cm_artist_ids.sql")
    ]


def get_active_channel_ids(
    bq_client: BigqueryClient,
    sql_dir: PosixPath
) -> Sequence[str]:
    """Look up active YouTube channels in BigQuery.

    Args:
        bq_client: BigQuery client used to run the lookup.
        sql_dir: Directory containing the lookup SQL file.

    Returns:
        The IDs of active YouTube channels.
    """

    return [
        row.channel_id
        for row in bq_client.query_from_file(sql_dir/"get_active_channel_ids.sql")
    ]


def get_upload_ids(
    bq_client: BigqueryClient, 
    sql_dir: PosixPath
) -> Sequence[Row]:
    """Look up the uploads playlists for active YouTube channels and. 
    Set the channel's `needs_initial_sync` flag from `False` to `True`
    after its first run.

    Args:
        bq_client: BigQuery client used to run the lookup.
        sql_dir: Directory containing the lookup SQL file.

    Returns:
        BigQuery rows containing uploads playlist IDs.
    """

    upload_data = list(bq_client.query_from_file(sql_dir/"get_upload_ids.sql"))
    bq_client.query_from_file(sql_dir/"complete_initial_sync.sql")
    return upload_data


def get_video_ids(
    bq_client: BigqueryClient, 
    sql_dir: PosixPath
) -> Sequence[str]:
    """Look up videos that meet the tracking criteria.

    Args:
        bq_client: BigQuery client used to run the lookup.
        sql_dir: Directory containing the lookup SQL file.

    Returns:
        The IDs of videos selected for ingestion.
    """

    return [
        row.video_id
        for row in bq_client.query_from_file(sql_dir/"get_video_ids.sql")
    ]


def get_threads_video_ids(
    bq_client: BigqueryClient, 
    sql_dir: PosixPath,
    *,
    parameters: dict = None
) -> Sequence[Row]:
    """Look up videos eligible for comment thread ingestion. 
    Update `last_comment_synced_at` for the selected videos.

    Args:
        bq_client: BigQuery client used to run the lookup.
        sql_dir: Directory containing the lookup SQL file.
        parameters: Optional named parameters for the lookup query.

    Returns:
        BigQuery rows containing the IDs of eligible videos.
    """

    video_data = list(bq_client.query_from_file(
        sql_dir/"get_threads_video_ids.sql",
        parameters=parameters
    ))
    sync_time = datetime.now(timezone.utc).isoformat()
    bq_client.query_from_file(
        sql_dir/"update_last_comment_synced_time.sql", 
        parameters={ "last_comment_synced_at": 
            {
                "type": "TIMESTAMP", 
                "value": sync_time
        }}
    )

    return video_data