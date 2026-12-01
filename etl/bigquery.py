import logging
import pandas as pd
from hashlib import sha256
from pathlib import PosixPath

from google.cloud import bigquery
from google.api_core.exceptions import Conflict

from etl.config import BigqueryConfig


logger = logging.getLogger(__name__)


class BigqueryClient:
    """Run SQL queries and load local CSV files into BigQuery."""

    def __init__(self, cfg: BigqueryConfig):
        """Initialize the client with the supplied BigQuery configuration.

        Args:
            cfg: Configuration used to initialize the client.
        """
        self.run_id = cfg.run_id
        self.creds= cfg.creds
        self.client = bigquery.Client(
            credentials = self.creds, 
            project = self.creds.project_id,
            location = cfg.location
        )

    
    def query_db(
        self, 
        sql_path: PosixPath,
        *,
        parameters: dict = None
    ) -> bigquery.table.RowIterator:
        """Execute a SQL query from sql file.

        Args:
            sql_path: Path to the file containing the SQL query.
            parameters: Optional mapping from named SQL parameters to
                their values. Omit the `@` prefix from the keys. 
                For example, use `{"run_id": "abc123"}` for `@run_id`.

        Returns:
            An iterator over the rows returned by BigQuery.
        """

        query = sql_path.read_text(encoding="utf-8")

        query_parameters = [bigquery.ScalarQueryParameter("run_id", "STRING", self.run_id)]
        while parameters:
            column, (data_type, val) = parameters.popitem()
            query_parameters.append(bigquery.ScalarQueryParameter(column, data_type, val))

        job_config = bigquery.QueryJobConfig(query_parameters=query_parameters)

        batch_key = sha256(f"{sql_path.stem}\n{self.run_id}".encode("utf-8")).hexdigest()
        job_id = f"{sql_path.stem}_{batch_key}"

        try:
            job = self.client.query(
                query,
                job_id=job_id,
                job_config=job_config,
            )
        except Conflict:
            job = self.client.get_job(job_id)

        result = job.result()
        
        logger.info(f"{self.run_id} - {sql_path.stem}: {result.total_rows} rows")

        return result


    def ingest_from_csv(
        self,
        table_id: str,
        file_path: PosixPath,
        schema: dict,
    ) -> None:
        """Load a CSV file into a BigQuery table.

        Args:
            table_id: Destination table ID in `dataset.table` format.
            file_path: Path to the CSV file.
            schema: Mapping from column names to BigQuery data types,
                such as `{"video_id": "STRING", "rank": "INT64"}`.
        """

        job_config = bigquery.LoadJobConfig(
            schema = [
                bigquery.SchemaField(col, val)
                for col, val in schema.items()
            ],
            skip_leading_rows = 1,
            source_format = bigquery.SourceFormat.CSV,
            create_disposition = bigquery.CreateDisposition.CREATE_IF_NEEDED,
            write_disposition = bigquery.WriteDisposition.WRITE_TRUNCATE,
        )
        
        df = pd.read_csv(file_path)
        
        job = self.client.load_table_from_dataframe(
            df,
            table_id,
            job_config=job_config
        )
        logger.info(f"{self.run_id} - {file_path.name} -> {table_id}: {job.output_rows} rows")