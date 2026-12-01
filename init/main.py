import json
import logging

from pathlib import Path

from etl.bigquery import BigqueryClient
from etl.config import BigqueryConfig


logger = logging.getLogger(__name__)


class Initialization:
    def __init__(self, run_id):
        self.run_id = run_id
        self.init_path = Path(__file__).resolve().parent

    
    def create_tables(self, bigquery: BigqueryClient) -> None:
        sql_path = self.init_path/"sql"
        sql_files = list(sql_path.glob("*.sql"))

        for sql_file in sql_files:
            logger.info(f"Loading tables in dataset {sql_file.stem} ...")
            bigquery.query_db(sql_path/sql_file)
        
        logger.info("Success: Create tables !!!")        
            

    def ingest_seed_data(self, bigquery: BigqueryClient) -> None:
        with open(self.init_path/"metadata.json", "r") as file:
            csv_meta = json.load(file)

        for table_id, file_name, schema in csv_meta:
            logger.info(f"Loading tables in dataset {Path(file_name).stem} ...")
            bigquery.ingest_from_csv(
                table_id = table_id,
                file_path = self.init_path / "csv" / file_name,
                schema = schema,
            )
        logger.info("Success: Ingest seed data !!!")


    def run(self, bigquery_cfg: BigqueryConfig | None) -> None:
        if not bigquery_cfg:
            bigquery_cfg = BigqueryConfig(run_id = self.run_id)
        bigquery = BigqueryClient(bigquery_cfg)

        self.create_tables(bigquery)
        self.ingest_seed_data(bigquery)

        logger.info("Successful Initialization Data PipeLine !!!")
