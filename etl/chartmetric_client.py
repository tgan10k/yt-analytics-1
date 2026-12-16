import requests
import time
import logging
from datetime import datetime, timezone
from typing import Mapping
from requests.exceptions import ConnectionError, HTTPError, SSLError, Timeout


from etl.config import ChartMetricConfig

_RETRYABLE_HTTP_STATUSES = {429, 500, 502, 503, 504}

logger = logging.getLogger(__name__)


class ChartMetricClient:
    """Fetch Chart Metrics API data and wrap each response in a raw ingestion row.

    Each row contains `run_id`, `extracted_at`, `source`,
    and `payload` (the original API response).
    """
    BASE_URL = "https://api.chartmetric.com/api"
    def __init__(self, cfg: ChartMetricConfig):
        """Initialize the Chart Metrics client.

        Args:
            cfg: Configuration for the Chart Metrics API client.
        """

        self.run_id = cfg.run_id
        self._max_attempts = cfg.retries
        self._refresh_token = cfg.refresh_token

        self._token = None
        self._exp = 0

    
    def _access_token(self):
        if self._token and time.time() < self._exp - 60:
            return self._token

        res = requests.post(f'{self.BASE_URL}/token', json={'refreshtoken': self._refresh_token}).json()
        self._token = res['token']
        self._exp = time.time() + res['expires_in']
        return self._token


    def _fetch(
        self, endpoint: str, *, params: Mapping | None = None
    ):
        for attempt in range(1, self._max_attempts + 1):
            try:
                response = requests.get(
                    f"{self.BASE_URL}{endpoint}",
                    headers={"Authorization": f"Bearer {self._access_token()}"},
                    params=params,
                    timeout=(5, 30),
                )
                response.raise_for_status()
            
            except SSLError:
                raise
            
            except HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else None
                if status not in _RETRYABLE_HTTP_STATUSES or attempt == self._max_attempts:
                    raise

                reason = f"HTTP {status}"

            except (Timeout, ConnectionError) as exc:
                if attempt == self._max_attempts:
                    raise

                reason = type(exc).__name__

            else:
                payload = response.json()
                if not isinstance(payload, dict):
                    raise ValueError("Expected a JSON object from the API")
                
                return payload
            
            delay = min(2 * attempt - 1, 5)
            logger.info(
                f"Retrying API request in {delay} after attempt {attempt}/{self._max_attempts}"
                f"reason={reason})"
            )
            time.sleep(delay)

        raise ValueError("_max_attempts must be at least 1")           


    def fetch_yt_artist_chart(self, *, country: str = "VN", date: str | None = None):
        extracted_time = datetime.now(timezone.utc).isoformat()
        response = self._fetch(
            "/charts/youtube/artists", 
            params = {
                "country_code": country,
                "date": date,
                "latest": str(bool(not date)).lower()
            }
        )
        return {
            "run_id": self.run_id,
            "extracted_at": extracted_time,
            "source": "youtube",
            "payload": response
        }


    def fetch_artist_map(self, artist_id, *, offset: int = 0, limit: int = 1, aggregate: bool = False):
        extracted_time = datetime.now(timezone.utc).isoformat()
        response = self._fetch(
            f"/artist/chartmetric/{artist_id}/get-ids", 
            params = {
                "offset": offset,
                "limit": limit,
                "aggregate": aggregate
            }
        )

        return {
            "run_id": self.run_id,
            "extracted_at": extracted_time,
            "source": "chartmetric",
            "payload": response
        }
