import logging
from pathlib import PosixPath

from etl.bigquery_client import BigqueryClient

logger = logging.getLogger(__name__)


def transform_artist_chart(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Transform raw artist chart data into a clean weekly chart snapshot.

    Args:
        bq_client: BigQuery client used to run the transformation.
        sql_dir: Directory containing the transformation SQL file.
    """

    bq_client.query_from_file(sql_dir/"transform_artist_chart.sql")
    logger.info("Successfully Transformation artist chart !!!")


def transform_artist_map(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Transform raw artist map data.

    Args:
        bq_client: BigQuery client used to run the transformation.
        sql_dir: Directory containing the transformation SQL file.
    """

    bq_client.query_from_file(sql_dir/"transform_artist_map.sql")
    logger.info("Successfully Transformation artist map !!!")


def transform_music_chart(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Transform raw music chart data into a clean weekly chart snapshot.

    Args:
        bq_client: BigQuery client used to run the transformation.
        sql_dir: Directory containing the transformation SQL file.
    """

    bq_client.query_from_file(sql_dir/"transform_music_chart.sql")
    logger.info("Successfully Transformation music chart !!!")


def sync_tracking_channel(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Update channel tracking status using the core list, latest artist chart and latest music chart.

    Args:
        bq_client: BigQuery client used to run the tracking update.
        sql_dir: Directory containing the tracking SQL file.
    """

    bq_client.query_from_file(sql_dir/"sync_tracking_core.sql")
    bq_client.query_from_file(sql_dir/"sync_tracking_artist_chart.sql")
    bq_client.query_from_file(sql_dir/"sync_tracking_chart.sql")
    logger.info("Successfully Sync tracking channels !!!")


def mark_topic_channel(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Flag Topic channels in the tracking table using raw channel metadata.

    Args:
        bq_client: BigQuery client used to run the tracking update.
        sql_dir: Directory containing the Topic channel SQL file.
    """

    bq_client.query_from_file(sql_dir/"mark_topic_channel.sql")
    logger.info("Successfully Mark Topic Channel")


def transform_channel(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Transform raw channel metadata and statistics into clean BigQuery tables.

    Args:
        bq_client: BigQuery client used to run the transformation.
        sql_dir: Directory containing the transformation SQL file.
    """

    bq_client.query_from_file(sql_dir/"transform_dim_channel.sql")
    bq_client.query_from_file(sql_dir/"transform_channel_stats.sql")
    logger.info("Successfully Transform Channel data")


def init_dim_video(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Initialize `dim_video` records from uploads playlist data.

    Use `video_id` and `channel_id` to create records for newly discovered
    videos. The pipeline uses `video_id` in a separate API call to fetch
    the remaining video details.

    Args:
        bq_client: BigQuery client used to initialize the records.
        sql_dir: Directory containing the initialization SQL file.
    """

    bq_client.query_from_file(sql_dir/"init_dim_video.sql")
    logger.info("Successfully Initialize Video")


def transform_video(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Transform raw video details and statistics into clean BigQuery tables.

    Args:
        bq_client: BigQuery client used to run the transformation.
        sql_dir: Directory containing the transformation SQL file.
    """

    bq_client.query_from_file(sql_dir/"transform_dim_video.sql")
    bq_client.query_from_file(sql_dir/"transform_video_stats.sql")
    logger.info("Successfully Transform Video data")


def transform_comment(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    """Transform raw comment thread responses into clean comment records.

    Args:
        bq_client: BigQuery client used to run the transformation.
        sql_dir: Directory containing the transformation SQL file.
    """
    
    bq_client.query_from_file(sql_dir/"transform_comment.sql")
    logger.info("Successfully Transform Comment data")