"""YouTube Analytics ETL pipeline."""
import os
import logging
import argparse
from uuid import uuid4
from datetime import datetime
from dotenv import load_dotenv

from google.oauth2 import service_account

from etl.utils import setup_logging
from etl.config import BigqueryConfig
from etl.bigquery_client import BigqueryClient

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

    return parser.parse_args()


class ETL:
    """Prepare an ETL run and dispatch the selected workflow."""
    
    def __init__(self):
        # Parse arg
        self.args = parse_args()

        # Prepare
        run_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.run_id = f"run_{run_time}_{str(uuid4())[:6]}"

        creds = service_account.Credentials.from_service_account_file(os.getenv("CRED_FILE"))
        bigquery_cfg = BigqueryConfig(
            run_id = self.run_id,
            creds = creds
        )
        self.bq_client = BigqueryClient(bigquery_cfg)

        # Config
        setup_logging(self.args.workflow, self.run_id)


    def init_run(self):
        """Run the first-time BigQuery setup.

        Create the required tables and load seed data before running the
        regular pipeline workflows for the first time.
        """
        init = Initialization(self.run_id)
        init.run(self.bq_client)


    # Map CLI workflow names to their handler methods.
    WORKFLOWS = {
        "init": init_run
    }
    def main(self):
        """Execute the handler for the selected workflow."""

        self.WORKFLOWS[self.args.workflow](self)

        
if __name__ == "__main__":
    etl = ETL()
    etl.main()