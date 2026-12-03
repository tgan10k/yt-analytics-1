"""Buffer raw API responses in RAM, then flush full or tail buffer to raw table. Use one buffer and loader per table."""

import json
import time
import logging
from uuid import uuid4
from typing import Any
from collections.abc import Sequence, Mapping

from google.api_core.exceptions import BadRequest, Forbidden, NotFound

from etl.bigquery_client import BigqueryClient


_RETRYABLE_REASONS = {
    "backendError", "internalError", "jobRateLimitExceeded", "rateLimitExceeded",
}

logger = logging.getLogger(__name__)

class BatchLoader:
    def __call__(
        self, rows: Sequence[dict[str, Any]], *, job_id_prefix: str
    ) -> dict: ...

class LoadSubmissionUnknown(RuntimeError):
    """The upload raised before returning a BigQuery job handle."""

class LoadJobFailed(RuntimeError):
    """BigQuery confirmed that the load job failed."""

class BigQueryLoader:
    """Reuse pending jobs and retry only confirmed transient job failures."""

    def __init__(
        self, 
        client: BigqueryClient, 
        table: str, 
        *,
        upload_retries : int = 6,
        max_attempts: int = 3
    ):
        if upload_retries < 0 or max_attempts < 1:
            raise ValueError("upload_retries must be non-negative and max_attempts positive")
        self._client = client
        self._table = table
        self._upload_retries = upload_retries
        self._max_attempts = max_attempts
        self._job = None
        self._prefix = None

    @property
    def table(self) -> str:
        return self._table

    def __call__(self, rows: Sequence[dict[str, Any]], *, job_id_prefix: str) -> str:
        if self._prefix is not None:
            if not self._prefix.startwith(job_id_prefix):
                raise RuntimeError("REsolve the previous batch first")
            if self._job is None:
                raise LoadSubmissionUnknown(f"Recover the job with prefix {self._prefix}")

        for attempt in range(1, self._max_attempts + 1):
            if self._job is None:
                self._submit(rows, job_id_prefix, attempt)

            try:
                self._job.result()
                logger.info(f"Load committed job_id={self._job.job_id}")
                return self._job.job_id
            except Exception as exc:
                if self._job.state != "DONE" or not self._job.error_result:
                    logger.warning(f"Load result uncertain: job_id={self._job.job_id}")
                    raise

                reason = self._job.error_result.get("reason")
                if reason not in _RETRYABLE_REASONS or attempt == self._max_attempts:
                    logger.exception(f"Load failed: job_id={self._job.job_id} reason={reason}")
                    raise LoadJobFailed(f"BigQuery load {self._job.job_id} failed: {reason}") from exc
                
                delay = 2 * min(attempt - 1, 5)
                logger.info(f"Retrying load: job_id={self._job.job_id} reason={reason} in {delay}")
                time.sleep(delay)
            finally:
                self._job = self._prefix = None

        raise AssertionError("No load attempt result")
            


    def _submit(self, rows: Sequence[dict[str, Any]], batch_prefix: str, attempt: int) -> None:

        prefix = self._prefix = f"{batch_prefix}{uuid4().hex}_"

        logger.info(f"Submitting load: table={self._table} prefix={prefix} attempt={attempt}")

        try:
            self._job = self._client.ingest_from_json(
                rows,
                self._table,
                job_id_prefix = prefix,
                num_retries = self._upload_retries
            )
        except (BadRequest, Forbidden, NotFound) as exc:
            self._prefix = None
            logger.error(f"Load rejected: prefix={prefix} error={type(exc).__name__}\n\t{exc}")
        except Exception as exc:
            logger.exception(f"Load submission uncertain: prefix={prefix}")
            raise LoadSubmissionUnknown(f"Load submission uncertain for prefix {prefix}") from exc

        logger.info(f"Load submitted: job_id={self._job.job_id}")


class IngestionBuffer:
    """Add one row per response and flush the tail when fetching finishes.
    If auto-flush fails, the row is already buffered. Call flush() again to
    resolve that batch before adding more rows.
    """

    def __init__(
        self,
        loader: BatchLoader,
        *,
        max_rows: int = 100,
        max_bytes: int = 8 * 1024 * 1024
    ) -> None:
        if max_rows < 1 or max_bytes < 1:
            raise ValueError("max_rows and max_bytes must be positive")

        self._loader = loader
        self._max_rows = max_rows
        self._max_bytes = max_bytes
        self._table = self._loader.table.split(".")[-1]
        self._rows = []
        self._size_bytes = 0
        self._batch_prefix: str | None = None

    def add(self, row: Mapping[str, Any]) -> None:
        """Add row to buffer
        
        Args:
            row: a raw API response and its metadata
        """
        if self._batch_prefix is not None:
            raise RuntimeError("Resolve the pending batch with flush() first")
        
        self._size_bytes += len(json.dumps(row)) + 1
        self._rows.append(row)

        if len(self._rows) >= self._max_rows or self._size_bytes >= self._max_bytes:
            self.flush()


    def flush(self) -> str | None:
        """Commit buffered rows and return the actual BigQuery job ID"""
        if not self._rows:
            return None

        if self._batch_prefix is None:
            self._batch_prefix = f"{self._table}_ingest_{uuid4().hex}_"

        logger.info(f"Flushing {len(self._rows)} raw rows batch={self._batch_prefix}")
        job_id = self._loader(self._rows, job_id_prefix=self._batch_prefix)

        self._rows = []
        self._size_bytes = 0
        self._batch_prefix= None

        return job_id