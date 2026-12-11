import time
import logging
import pandas as pd
from uuid import uuid4
from pathlib import PosixPath
from typing import Any
from collections.abc import Sequence
from requests.exceptions import RequestException
from concurrent.futures import TimeoutError as FutureTimeoutError

from google.cloud import bigquery
from google.auth.exceptions import TransportError
from google.api_core.exceptions import (
    BadRequest, Forbidden, NotFound, GoogleAPICallError, RetryError
)

from etl.config import BigqueryConfig


logger = logging.getLogger(__name__)

_RETRYABLE_REASONS = {
    "backendError",
    "internalError",
    "jobBackendError",
    "jobInternalError",
    "jobRateLimitExceeded",
    "rateLimitExceeded"
}

_RPC_ERRORS = (
    GoogleAPICallError,
    RetryError,
    TransportError,
    RequestException,
    FutureTimeoutError
)

class QueryOutcomeUnknown(RuntimeError):
    """The query may have run. Use the job reference to check its outcome."""

    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"Query outcome unknown for job_id={job_id}")


class BigqueryClient:
    """Run SQL queries and load local CSV files into BigQuery."""

    def __init__(self, cfg: BigqueryConfig):
        """Initialize the client with the supplied BigQuery configuration.

        Args:
            cfg: Configuration used to initialize the client.
        """
        self._run_id = cfg.run_id

        _creds = _project_id = None
        if cfg.creds:
            _creds = cfg.creds
            _project_id = _creds.project_id

        self._client = bigquery.Client(
            credentials = _creds, 
            project = _project_id,
            location = cfg.location
        )

    def _get_query_job(self, job_id: str) -> bigquery.QueryJob:
        try:
            return self._client.get_job(job_id)
        except _RPC_ERRORS as exc:
            logger.exception(f"Could not verify query: job_id={job_id}")
            raise QueryOutcomeUnknown(job_id) from exc
    
    def query(
        self, 
        query: str,
        name: str,
        *,
        parameters: dict = None,
        max_attempts: int = 3
    ) -> bigquery.table.RowIterator:

        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")

        query_parameters = [bigquery.ScalarQueryParameter("run_id", "STRING", self._run_id)]
        while parameters:
            col_name, param = parameters.popitem()
            query_parameters.append(bigquery.ScalarQueryParameter(col_name, param["type"], param["value"]))

        job_config = bigquery.QueryJobConfig(query_parameters=query_parameters)

        query_id = uuid4().hex
        for attempt in range(1, max_attempts + 1):
            job_id = f"{name}_{attempt}_{query_id}"
            started_at = time.monotonic()
            try:
                job = self._client.query(
                    query,
                    job_id = job_id,
                    job_config = job_config,
                    job_retry = None
                )
            except (BadRequest, Forbidden, NotFound):
                logger.exception(f"Query submission rejected: name={name} job_id={job_id}")
                raise
            except _RPC_ERRORS:
                logger.warning(f"Checking query submission: name={name} job_id={job_id}")
                job = self._get_query_job(job_id)

            try:
                rows = job.result()
            except _RPC_ERRORS as first_error:
                error = first_error
                if job.state != "Done" or not job.error_result:
                    logger.warning(f"Checking query result: name-={name} job_id={job_id}")
                    job = self._get_query_job(job_id)
                    try:
                        rows = job.result(job_retry=None)
                    except _RPC_ERRORS as second_error:
                        if job.state != "Done" or not job.error_result:
                            logger.exception(f"Query outcome unknown: name={name} job_id={job_id}")
                            raise QueryOutcomeUnknown(job_id) from second_error
                        error = second_error
            else:
                error = None

            if error is not None:
                reason = job.error_result.get("reason")
                if reason not in _RETRYABLE_REASONS or attempt == max_attempts:
                    logger.exception(f"Query failed: name={name} job_id={job_id} reason={reason}")
                    raise error
                
                delay = 2 * min(attempt - 1, 5)
                logger.info(f"Retrying query: name={name} job_id={job_id} reason={reason} in {delay}")
                time.sleep(delay)
                continue

            
            logger.info(f"Query completed name={name} job_id={job_id} elapsed_s={(time.monotonic() - started_at):.2f}")
            return rows

        raise AssertionError("No query attempt result")

    def query_from_file(
        self, 
        sql_path: PosixPath, 
        *,
        parameters: dict = None,
        max_attempts: int = 3
    ) -> bigquery.table.RowIterator:
        """Execute a SQL query file.

        Args:
            sql_path: Path to the file containing the SQL query.
            parameters: Optional mapping from named SQL parameters to
                their values. Omit the `@` prefix from the keys. 
                For example, use `{"run_id": "abc123"}` for `@run_id`.

        Returns:
            An iterator over the rows returned by BigQuery.
        """
        query = sql_path.read_text("utf-8")
        return self.query(query, sql_path.stem, parameters = parameters, max_attempts = max_attempts)


    def ingest_from_csv(
        self,
        table: str,
        file_path: PosixPath,
        schema: dict,
    ) -> None:
        """Load a CSV file into a BigQuery table.

        Args:
            table: Destination table ID in `dataset.table` format.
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
        
        job = self._client.load_table_from_dataframe(
            df,
            table,
            job_config=job_config
        )
        logger.info(f"{self._run_id} - {file_path.name} -> {table}: {len(df)} rows")


    def ingest_from_json(
        self,
        rows: Sequence[dict[str, Any]],
        table: str,
        *,
        job_id_prefix: str,
        num_retries: int = 6,
    ) -> bigquery.job.load.LoadJob:
        """Load json data into a BigQuery table.
        
        Args:
            rows: Records to load. Each dictionary represents one row and
                maps BigQuery column names to JSON-serializable values.
            table: Destination table ID in `dataset.table` format.
            job_id_prefix: Prefix used to generate the BigQuery load job ID
            num_retries: Maximum number of retries for the upload request.
            Defaults to 6.
        
        Returns:
            The submitted load job
        """

        cfg = bigquery.LoadJobConfig(
            source_format = bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition = bigquery.WriteDisposition.WRITE_APPEND,
            create_disposition = bigquery.CreateDisposition.CREATE_NEVER,
            max_bad_records = 0
        )
        job = self._client.load_table_from_json(
            rows,
            table,
            job_config = cfg,
            job_id_prefix = job_id_prefix,
            num_retries = num_retries
        )
        logger.info(f"{self._run_id} - {table}: {len(rows)} rows")

        return job