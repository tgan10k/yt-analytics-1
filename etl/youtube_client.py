import logging
from datetime import datetime, timezone
from typing import Any, Mapping

from googleapiclient.discovery import build

from etl.config import YoutubeConfig


logger = logging.getLogger(__name__)


class YoutubeClient:
    def __init__(self, cfg: YoutubeConfig):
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
        """Fetch video data from a playlist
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
        """Fetch thread data from a video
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
        """Fetch channel data from these ids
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