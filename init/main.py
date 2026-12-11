"""First-time setup for the YouTube Analytics pipeline."""
import json
import logging

from pathlib import Path

from etl.bigquery_client import BigqueryClient


logger = logging.getLogger(__name__)


class Initialization:
    """Prepare BigQuery before running the regular pipeline workflows.

    Run this workflow during the initial setup of each environment. It creates
    the required BigQuery tables and then loads the seed data.
    """

    def __init__(self, run_id):
        """Initialize the workflow for a specific setup run.

        Args:
            run_id: Identifier for this initialization run.
        """
        self.run_id = run_id
        self.init_path = Path(__file__).resolve().parent


    def create_datasets(self, bq_client: BigqueryClient) -> None:
        """Create the BigQuery datasets required by the pipeline.
        
        Args:
            bigquery: Client used to execute the table creation statements.
        """
        logger.info(f"Creating datasets ...")
        bq_client.query_from_file(self.init_path/"sql"/"datasets.sql")
    
    def create_tables(self, bq_client: BigqueryClient) -> None:
        """Create the BigQuery tables required by the pipeline.

        Args:
            bigquery: Client used to execute the table creation statements.
        """
        sql_dir = self.init_path/"sql"
        sql_files = list(sql_dir.glob("*_tables.sql"))

        for sql_file in sql_files:
            logger.info(f"Creating tables in dataset {sql_file.stem} ...")
            bq_client.query_from_file(sql_dir/sql_file)
        
        logger.info("Successfully Create tables !!!")        
            

    def ingest_seed_data(self, bq_client: BigqueryClient) -> None:
        """Load the initial seed data into the destination BigQuery tables.

        Args:
            bigquery: Client used to load the seed data.
        """
        with open(self.init_path/"metadata.json", "r") as file:
            csv_meta = json.load(file)

        for table, file_name, schema in csv_meta:
            logger.info(f"Loading data {Path(file_name).stem} into table ...")
            bq_client.ingest_from_csv(
                table = table,
                file_path = self.init_path / "csv" / file_name,
                schema = schema,
            )
        logger.info("Successfully Ingest seed data !!!")


    def run(self, bq_client: BigqueryClient | None) -> None:
        """Run the initial setup by creating tables and then loading seed data.

        Args:
            bigquery_cfg: BigQuery configuration for this initialization run.
        """

        self.create_datasets(bq_client)
        self.create_tables(bq_client)
        self.ingest_seed_data(bq_client)

        logger.info("Successful Initialization Data PipeLine !!!")
