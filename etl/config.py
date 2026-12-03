from typing import Any
from pathlib import PosixPath
from dataclasses import dataclass
from google.oauth2 import service_account

RawResponse = dict[str, Any]

@dataclass
class BigqueryConfig:
    run_id: str
    location: str = "asia-southeast1",
    creds: service_account.Credentials | None = None
    sql_path: PosixPath | None = None

@dataclass
class YoutubeConfig:
    run_id: str
    api_key: str
    retries: int = 3
    api_service_name: str = "youtube"
    api_version: str = "v3"