from pathlib import PosixPath
from dataclasses import dataclass
from google.oauth2 import service_account

@dataclass
class BigqueryConfig:
    run_id: str
    location: str = "asia-southeast1",
    creds: service_account.Credentials | None = None
    sql_path: PosixPath | None = None
