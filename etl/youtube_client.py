import logging
from datetime import datetime, timezone
from typing import Any, Mapping

from google.cloud import secretmanager
from googleapiclient.discovery import build

from etl.config import YoutubeConfig


logger = logging.getLogger(__name__)


def get_youtube_api_key(project_id: str) -> str:
    """Load the YouTube Data API key from Secret Manager.

    Args:
        project_id: ID of the Google Cloud project containing the secret.

    Returns:
        The API key from the latest version of the ``youtube-api-key`` secret.
    """
    
    with secretmanager.SecretManagerServiceClient() as client:
        response = client.access_secret_version(
            request = {
                "name": f"projects/{project_id}/secrets/yt-api-key/versions/latest"
            }
        )
    return response.payload.data


class YoutubeClient:
    """Fetch YouTube API data and wrap each response in a raw ingestion row.

    Each row contains `run_id`, `extracted_at`, `source` (always `"youtube"`),
    and `payload` (the original API response).
    """

    def __init__(self, cfg: YoutubeConfig):
        """Initialize the YouTube client.

        Args:
            cfg: Configuration for the YouTube API client.
        """

        self.run_id = cfg.run_id
        self.retries = cfg.retries
        self.client = build(
            cfg.api_service_name, 
            cfg.api_version, 
            developerKey = cfg.api_key
        )


    def fetch_playlist_video(
        self, 
        playlist_id: str, 
        *, 
        needs_initial_sync: bool = False,
        part: str = "snippet,contentDetails"
    ):
        """Fetch playlist items for an initial or incremental sync.

        Args:
            playlist_id: YouTube playlist ID.
            needs_initial_sync: Whether the playlist needs its first sync.
            part: Comma-separated playlist item resource parts to request.

        Yields:
            One raw ingestion row per API response page.
        """

        page_token = None
        cnt = 0
        
        while cnt == 0 or page_token:
            extracted_time = datetime.now(timezone.utc).isoformat()

            request = self.client.playlistItems().list(
                part=part,
                maxResults=50,
                pageToken=page_token,
                playlistId=playlist_id
            )
            response = request.execute(num_retries = self.retries)
            page_token = response["nextPageToken"] if "nextPageToken" in response else None
            cnt += len(response["items"])

            logger.info(f"Fetch videos in upload: run_id={self.run_id} - time={extracted_time} - {cnt} records")
            
            yield {
                "run_id": self.run_id,
                "extracted_at": extracted_time,
                "source": "youtube",
                "payload": response
            }

            if not needs_initial_sync:
                break


    def fetch_thread(
        self, 
        video_id: str, 
        *,
        part: str = "id,snippet,replies",
        order: str = "time",
        total_threads: int = 100, 
        max_results: int = 100
    ):
        """Fetch comment threads for a YouTube video.

        Args:
            video_id: YouTube video ID.
            part: Comma-separated comment thread resource parts to request.
            order: Sort order for the comment threads.
            total_threads: Target number of threads to fetch across all pages.
            max_results: Requested number of threads per page.

        Yields:
            One raw ingestion row per API response page.
        """

        page_token = None
        total_cnt = total_threads
        while total_cnt == total_threads or (total_cnt > 0 and page_token):
            cnt = min(total_cnt, max_results)
            extracted_time = datetime.now(timezone.utc).isoformat()

            request = self.client.commentThreads().list(
                part=part,
                maxResults=cnt,
                order=order,
                pageToken=page_token,
                videoId=video_id
            )
            response = request.execute(num_retries = self.retries)
            page_token = response["nextPageToken"] if "nextPageToken" in response else None
            total_cnt -= cnt

            logger.info(f"Fetch threads: run_id={self.run_id} - time={extracted_time} - {cnt} records")
            yield {
                "run_id": self.run_id,
                "extracted_at": extracted_time,
                "source": "youtube",
                "payload": response
            }


    def fetch_channel(
        self, 
        channel_ids: str,
        *,
        part: str = "snippet,contentDetails,statistics,topicDetails",
        max_results: int = 50
    ) -> Mapping[str, Any]:
        """Fetch data for a batch of YouTube channels.

        Args:
            channel_ids: Comma-separated YouTube channel IDs.
            part: Comma-separated channel resource parts to request.
            max_results: Requested result limit for the API call.

        Returns:
            A raw ingestion row containing the API response.
        """

        extracted_time = datetime.now(timezone.utc).isoformat()

        request = self.client.channels().list(
            part=part,
            maxResults=max_results,
            id=channel_ids
        )
        response = request.execute(num_retries = self.retries)
        cnt = len(response["items"])
        logger.info(f"Fetch channels: run_id={self.run_id} - time={extracted_time} - {cnt} records")

        return {
            "run_id": self.run_id,
            "extracted_at": extracted_time,
            "source": "youtube",
            "payload": response
        }


    def fetch_video(
        self, 
        video_ids: str,
        *,
        part: str = "snippet,contentDetails,statistics",
        max_results: int = 50
    ) -> Mapping[str, Any]:
        """Fetch data for a batch of YouTube videos.

        Args:
            video_ids: Comma-separated YouTube video IDs.
            part: Comma-separated video resource parts to request.
            max_results: Requested result limit for the API call.

        Returns:
            A raw ingestion row containing the API response.
        """
        
        extracted_time = datetime.now(timezone.utc).isoformat()

        request = self.client.videos().list(
            part=part,
            maxResults=max_results,
            id=video_ids
        )
        response = request.execute(num_retries = self.retries)

        cnt = len(response["items"])
        logger.info(f"Fetch videos: run_id={self.run_id} - time={extracted_time} - {cnt} records")

        return {
            "run_id": self.run_id,
            "extracted_at": extracted_time,
            "source": "youtube",
            "payload": response
        }
        

    def fetch_comment(
        self, 
        video_ids: str,
        *,
        part: str = "id,snippet",
        max_results: int = 50
    ) -> Mapping[str, Any]:
        """Fetch YouTube comments in a single API request.

        Args:
            video_ids: Comma-separated IDs used to look up comments.
            part: Comma-separated comment resource parts to request.
            max_results: Requested result limit for the API call.

        Returns:
            A raw ingestion row containing the API response.
        """
        
        extracted_time = datetime.now(timezone.utc).isoformat()

        request = self.client.videos().list(
            part=part,
            maxResults=max_results,
            id=video_ids
        )
        response = request.execute(num_retries = self.retries)

        cnt = len(response["items"])
        logger.info(f"Fetch child comments: run_id={self.run_id} - time={extracted_time} - {cnt} records")

        return {
            "run_id": self.run_id,
            "extracted_at": extracted_time,
            "source": "youtube",
            "payload": response
        }