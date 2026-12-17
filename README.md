
# YouTube Music Analytics
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Google Cloud](https://img.shields.io/badge/Google%20Cloud-4285F4?style=flat-square&logo=googlecloud&logoColor=white)](https://cloud.google.com/)
[![GitHub License](https://img.shields.io/github/license/tgan10k/yt-analytics-1?style=flat-square)](https://github.com/tgan10k/yt-analytics-1/blob/HEAD/LICENSE)

YouTube Music Analytics is a data pipeline for tracking Vietnamese Music on YouTube. The resulting tables support analysis of chart movement, video performance, and audience engagement over time.

## Table of Contents

* [Run the pipeline](#run-the-pipeline)
    * [Prerequisites](#prequisites)
    * [Configure](#configure)
    * [First run](#first-run-setup)
    * [Make targets](#make-targets)
    * [Cron schedule](#cron-schedule)
* [Architecture](#architecture)
* [Data Flow](#data-flow)
    * [Raw data](#raw-data)
    * [Clean data](#clean-data)
* [Tracking and refresh rules](#tracking-and-refresh-rules)
    * [Channels](#channels)
    * [Videos](#videos)
    * [Comments](#comments)
* [Logs and recovery](#logs-and-recovery)

## Run the pipeline
### Prerequisites
1. [Git version >= 2.34.1](https://github.com/git-guides/install-git)
2. [Python version >= 3.11](https://www.python.org/downloads/)
3. GNU make >= 4.3
4. A Google Cloud project with BigQuery and Secret Manager enabled, plus access to the YouTube Data API v3 and Chartmetric API
5. A Compute Engine VM with cron for scheduled runs

### Configure
1. Attach a service account to the VM. The pipeline uses Application Default Credentials (ADC) to access Google Cloud.
2. Give the account permissions to run BigQuery jobs and to create or update the target warehouse objects. Configure the VM with the `Allow full access to all Cloud API` access scope. [Compute Engine service accounts](https://docs.cloud.google.com/compute/docs/access/service-accounts)
3. Store the YouTube API key and the Chartmetric refresh token in Secret Manager and grant the VM service account access to that secret. [Secret Manager access control](https://docs.cloud.google.com/secret-manager/docs/access-control)

### First run (Setup)
All the commands shown below are to be run via the terminal. Clone and move into the repository, as shown below.
```bash
git clone https://github.com/tgan10k/yt-analytics-1.git
cd yt-analytics-1
make setup
```

### Make targets

We have some helpful make commands for working with our systems. Shown below are the make commands and their behaviours
| Command | Behavior | When to run |
| --- | --- | --- |
| make setup | Create `.venv` and install Python dependencies.| When setting up the Python environment separately. |
| make install | Install or update Python dependencies. | When the dependency requirements change. 
| make bq-setup | Create Bigquery datasets and tables, then ingest seed data | When initializing the warehouse separately. |
| make bootstrap | Set up the environment and warehouse, then execute the weekly workflow. | On the first deployment. |
| make daily-run | Discover uploads, refresh selected videos, and ingest eligible comment threads. |On the daily schedule or manually. |
| make weekly-run | Refresh chart data and channel tracking, then collect and transform channel data. | On the weekly schedule or manually. |

### Cron schedule

| Workflow | Vietnam time (UTC+7) | UTC on the VM |
| --- | --- | --- |
| Daily | 07:00 every day | 00:00 every day |
| Daily | 23:00 Tuesday–Sunday | 16:00 Tuesday–Sunday |
| Weekly | 23:00 Monday | 16:00 Monday |

For a VM whose cron daemon uses UTC, add the following entries with crontab -e. Replace <vm-user> and adjust the checkout path if needed.

```cron
0 0 * * * cd /home/<vm-user>/yt-analytics-1 && /usr/bin/make daily-run
0 16 * * 2-6,0 cd /home/<vm-user>/yt-analytics-1 && /usr/bin/make daily-run
0 16 * * 1 cd /home/<vm-user>/yt-analytics-1 && /usr/bin/make weekly-run
```

## Architecture
Our data pipeline architecture is as follows (from left to right):
| Component | Role |
| --- | --- |
| Chartmetric API | Supplies the weekly YouTube Top 20 artist chart and cross-platform artist ID mappings used to identify channels. |
| YouTube Data API v3 | Supplies items from the configured Top 100 music chart playlist, channel data, uploads, video details, and comment threads. |
| Google Compute Engine | Runs the Python ingestion workflows and submits SQL jobs to BigQuery. |
| BigQuery | Stores raw API responses, transforms them into clean tables, and provides views that select what to collect next. |
| Cron | Triggers the daily and weekly workflows on the VM. |

<p align="center">
    <img src="assets/img/Architecture.png" alt="Architecture">
</p>

## Data Flow
1. **Track channels.** Resolve channel candidates from the music video chart, the artist chart, and the core channel list. Store their eligibility in the tracking table and use the active-channel view to drive ingestion.
2. **Discover and refresh videos.** Read the uploads playlists for active channels and initialize newly discovered records in `dim_video`. Fetch detailed metadata and statistics in a separate API step for videos selected by the tracking filters.
3. **Collect comments.** Select eligible videos using the music chart, video metadata, and active channel data. Fetch and transform comment threads according to each video's sync policy.

<p align="center">
    <img src="assets/img/DFD.png" alt="DFD">
</p>

### Raw data
Python buffers API responses in memory and writes them to BigQuery in batches. Raw rows retain the run ID, extraction timestamp, source, and API payload.
| Column | Definition |
| --- | --- |
| `run_id`| ID of the run |
| `extracted_at` | Extraction Timestamp (Call API). |
| `ingested_at`| BigQuery Ingestion Timestamp. |
| `source` | Source of payload. |
| `payload` | Raw response of API. |

### Clean data
SQL transformations populate the clean tables.
| Output | What it stores |
| --- | --- |
| `artist_chart`, `music_chart` | Weekly rankings for the Top 20 artists and Top 100 music videos, respectively. |
| `artist_map` | Cross-platform artist identifiers used to resolve chart artists to YouTube channels. |
| `dim_channel`, `dim_video` | Channel and video metadata. |
| `channel_stats`, `video_stats` | Observations of channel and video metrics over time. |
| `comment` | Comment records extracted from collected threads. |
| `tracking_channel`, `view_active_channel`, `view_comment_video` | Channel tracking state and the lookups that drive recurring ingestion. |

## Tracking and refresh rules
### Channels
| Tracking source | How channels qualify | When eligibility from this source ends |
| --- | --- | --- |
| Weekly YouTube Top 100 Music Chart | A music video from the channel appears in the weekly chart. | After a 30-day grace period following the channel's exit from the chart. |
| Weekly YouTube Top 20 Artist Chart via Chartmetric | A ranked artist maps to the channel through Chartmetric's artist ID mapping. | When the channel is no longer represented in the latest artist chart. |
| Core Channels | Stakeholders or the data team select channels for ongoing tracking and analysis. | When the channel is removed from the core list. |

<p align="center">
    <img src="assets/img/channels-timeline.png" alt="Channel Lifecycle">
</p>

### Videos

| Sync stage | Videos fetched |
| --- | --- |
| First sync for an active channel | Fetch the full available uploads history for that channel and load video details for the discovered uploads. |
| Subsequent syncs | Refresh videos published within the past year or currently on the music chart. |

<p align="center">
    <img src="assets/img/videos-timeline.png" alt="Channel Lifecycle">
</p>

### Comments

| Video eligibility | Comment sync frequency |
| --- | --- |
| Currently on the music chart, or published within the past 7 days | Every daily workflow run |
| Left the music chart within the past 7 days, or published more than 7 and up to 14 days ago | Once every 2 days |

<p align="center">
    <img src="assets/img/comments-timeline.png" alt="Channel Lifecycle">
</p>

| Sync case | Default fetch limits per video |
| --- | --- |
| First comment sync | 200 top-level comments ordered by relevance and 300 ordered by time |
| Subsequent sync for a video currently on the chart | 200 top-level comments ordered by time |
| Subsequent sync for a recently published video | 100 top-level comments ordered by time |

## Logs and recovery

- Find the run log under `logs/<workflow>/` using its `run_id`. Use the log to identify the failed step and any recorded BigQuery job ID.
- If BigQuery returned an uncertain job outcome, check the original job before submitting another write. Earlier raw batches may already have loaded successfully.
- If a BigQuery request reports a missing OAuth scope, check the VM's access scope and the attached service account's IAM permissions. [Compute Engine service accounts](https://docs.cloud.google.com/compute/docs/access/service-accounts)
