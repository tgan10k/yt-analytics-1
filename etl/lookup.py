import logging
from datetime import datetime, timezone
from pathlib import PosixPath
from collections.abc import Sequence
from google.cloud.bigquery.table import Row

from etl.bigquery_client import BigqueryClient

logger = logging.getLogger(__name__)


def get_active_channel_ids(
    bq_client: BigqueryClient,
    sql_dir: PosixPath
) -> Sequence[str]:
    return [
        row.channel_id
        for row in bq_client.query_from_file(sql_dir/"get_active_channel_ids.sql")
    ]


def get_upload_ids(
    bq_client: BigqueryClient, 
    sql_dir: PosixPath
) -> Sequence[Row]:
    upload_data = list(bq_client.query_from_file(sql_dir/"get_upload_ids.sql"))
    bq_client.query_from_file(sql_dir/"complete_initial_sync.sql")
    return upload_data


def get_video_ids(
    bq_client: BigqueryClient, 
    sql_dir: PosixPath
) -> Sequence[str]:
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