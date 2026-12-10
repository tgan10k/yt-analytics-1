"""YouTube Analytics ETL pipeline."""
import os
import json
import logging
import argparse
from uuid import uuid4
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

from google.oauth2 import service_account

from etl.utils import setup_logging
from etl.config import BigqueryConfig, YoutubeConfig
from etl.bigquery_client import BigqueryClient
from etl.youtube_client import YoutubeClient
from etl.ingest import (
    ingest_raw_music_chart,
    ingest_raw_channel,
    ingest_raw_upload,
    ingest_raw_thread,
    ingest_raw_video
)
from etl.transform import (
    transform_music_chart,
    sync_tracking_channel,
    mark_topic_channel,
    transform_channel,
    init_dim_video,
    transform_video,
    transform_comment
)
from etl.lookup import (
    get_active_channel_ids,
    get_upload_ids, 
    get_video_ids, 
    get_threads_video_ids
)
from init.main import Initialization


logger = logging.getLogger(__name__)
load_dotenv()


def parse_args() -> argparse.Namespace:
    """Parse the command-line arguments for an ETL run.

    Returns:
        The parsed arguments, including the selected workflow name.
    """
    parser = argparse.ArgumentParser(description="Youtube Analytics Data Pipeline")
    parser.add_argument("-w", "--workflow", type=str, default="daily", help="Workflow (default: daily)")
    parser.add_argument("-cfg", "--config-file", type=str, default="etl/config.json", help="Configuration File")
    parser.add_argument("--sql-dir", type=str, default="etl/sql/", help="SQL Scripts Directory")

    return parser.parse_args()


class ETL:
    """Prepare an ETL run and dispatch the selected workflow."""
    
    def __init__(self):
        # Parse arg
        self.args = parse_args()

        # Get env
        self.sql_dir = Path(self.args.sql_dir)
        self.chart_id = os.getenv("YOUTUBE_API__TOP_ID")
        with open(self.args.config_file, "r") as file:
            self.cfg = json.load(file)

        # Prepare
        run_time = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
        self.run_id = f"run_{run_time}_{str(uuid4())[:6]}"

        # Setup BigQuery Client
        creds = service_account.Credentials.from_service_account_file(os.getenv("CRED_FILE"))
        bq_cfg = BigqueryConfig(
            run_id = self.run_id,
            creds = creds
        )
        self.bq_client = BigqueryClient(bq_cfg)

        # Setup Youtube Client
        yt_cfg = YoutubeConfig(
            run_id = self.run_id,
            api_key = os.getenv("YOUTUBE_API__KEY")
        )
        self.yt_client = YoutubeClient(yt_cfg)

        # Config logging
        setup_logging(self.args.workflow, self.run_id)


    def daily_run(self):
        """Run the daily YouTube Analytics ingestion and transformation workflow.

        Discover videos from active channels, refresh tracked videos, and sync comments.
        """
        
        logger.info("Init Videos in Upload Playlists of Active Channels ...")
        upload_data = get_upload_ids(self.bq_client, self.sql_dir)
        ingest_raw_upload(self.yt_client, self.bq_client, upload_data)
        init_dim_video(self.bq_client, self.sql_dir)

        logger.info("Process Videos ...")
        video_ids = get_video_ids(self.bq_client, self.sql_dir)
        ingest_raw_video(self.yt_client, self.bq_client, video_ids)
        transform_video(self.bq_client, self.sql_dir)

        logger.info("Process Comments ...")
        threads_video_data = get_threads_video_ids(
            self.bq_client, 
            self.sql_dir,
            parameters=self.cfg["total_cmt_fetched"]
        )
        ingest_raw_thread(self.yt_client, self.bq_client, threads_video_data)
        transform_comment(self.bq_client, self.sql_dir)


    def weekly_run(self):
        """Run the daily YouTube Analytics ingestion and transformation workflow.
        
        Discover videos and channels from Youtube Music Chart, 
        sync active channels from core channels and in-chart channels, and run daily job.
        """

        logger.info("Process Music Chart ...")
        ingest_raw_music_chart(self.yt_client, self.bq_client, self.chart_id)
        transform_music_chart(self.bq_client, self.sql_dir)

        logger.info("Sync Active Channels ...")
        sync_tracking_channel(self.bq_client, self.sql_dir)
        
        logger.info("Process Channels ...")
        active_channel_ids = get_active_channel_ids(self.bq_client, self.sql_dir)
        ingest_raw_channel(self.yt_client, self.bq_client, active_channel_ids)
        mark_topic_channel(self.bq_client, self.sql_dir)
        transform_channel(self.bq_client, self.sql_dir)

        self.daily_run()


    def init_run(self):
        """Run the first-time BigQuery setup.

        Create the required tables and load seed data before running the
        regular pipeline workflows for the first time.
        """
        init = Initialization(self.run_id)
        init.run(self.bq_client)


    # Map CLI workflow names to their handler methods.
    WORKFLOWS = {
        "init": init_run,
        "daily": daily_run,
        "weekly": weekly_run
    }
    def main(self):
        """Execute the handler for the selected workflow."""

        self.WORKFLOWS[self.args.workflow](self)

        
if __name__ == "__main__":
    etl = ETL()
    etl.main()