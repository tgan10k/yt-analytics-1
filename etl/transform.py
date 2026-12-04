import logging
from pathlib import PosixPath

from etl.bigquery_client import BigqueryClient

logger = logging.getLogger(__name__)


def transform_music_chart(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"transform_music_chart.sql")
    logger.info("Successfully Transformation transform_music_chart !!!")


def sync_tracking_channel(bq_client: BigqueryClient, sql_dir: PosixPath) -> None:
    bq_client.query_from_file(sql_dir/"sync_tracking_core.sql")
    bq_client.query_from_file(sql_dir/"sync_tracking_chart.sql")
    logger.info("Successfully Transformation sync_tracking_channel !!!")
