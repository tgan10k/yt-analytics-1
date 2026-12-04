import logging
from pathlib import PosixPath
from collections.abc import Sequence

from etl.bigquery_client import BigqueryClient

logger = logging.getLogger(__name__)


def get_active_channel_ids(
    bq_client: BigqueryClient,
    sql_dir: PosixPath
) -> Sequence[str]:
    return [
        row.channel_id
        for row in bq_client.query_from_file(sql_dir/"fetch_active_channel_ids.sql")
    ]