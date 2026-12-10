import logging
from pathlib import PosixPath

from etl.bigquery_client import BigqueryClient

logger = logging.getLogger(__name__)


def transform_music_chart(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"transform_music_chart.sql")
    logger.info("Successfully Transformation music chart !!!")


def sync_tracking_channel(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"sync_tracking_core.sql")
    bq_client.query_from_file(sql_dir/"sync_tracking_chart.sql")
    logger.info("Successfully Sync tracking channels !!!")


def mark_topic_channel(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"mark_topic_channel.sql")
    logger.info("Successfully Mark Topic Channel")


def transform_channel(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"transform_dim_channel.sql")
    bq_client.query_from_file(sql_dir/"transform_channel_stats.sql")
    logger.info("Successfully Transform Channel data")


def init_dim_video(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"init_dim_video.sql")
    logger.info("Successfully Initialize Video")


def transform_video(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"transform_dim_video.sql")
    bq_client.query_from_file(sql_dir/"transform_video_stats.sql")
    logger.info("Successfully Transform Video data")


def transform_comment(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"transform_comment.sql")
    logger.info("Successfully Transform Comment data")