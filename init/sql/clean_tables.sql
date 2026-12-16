CREATE TABLE IF NOT EXISTS `clean.artist_chart` (
    run_id STRING NOT NULL,
    source STRING,
    period_end_date DATE,
    extracted_at TIMESTAMP,
    created_at TIMESTAMP,

    rank INTEGER, 
    artist_name STRING,
    chart_metric_id INTEGER,
    pre_rank INTEGER,
    peak_rank INTEGER,
    peak_date DATE,
    view_count INTEGER,
    country STRING
)
PARTITION BY period_end_date;

CREATE TABLE IF NOT EXISTS `clean.music_chart` (
    run_id STRING NOT NULL,
    source STRING,
    chart_published_date DATE,
    period_end_date DATE,
    extracted_at TIMESTAMP,
    created_at TIMESTAMP,

    rank INTEGER, 
    video_id STRING,
    video_title STRING,
    channel_id STRING,
    published_at TIMESTAMP
)
PARTITION BY period_end_date;

CREATE TABLE IF NOT EXISTS `clean.channel_stats` (
    channel_sk INT64 GENERATED ALWAYS AS IDENTITY(START WITH 1 INCREMENT BY 1) PRIMARY KEY NOT ENFORCED,
    channel_id STRING,
    view_count INTEGER,
    subcriber_count INTEGER,
    video_count INTEGER,

    run_id STRING NOT NULL,
    extracted_at TIMESTAMP,
    created_at TIMESTAMP
)
PARTITION BY DATE(extracted_at)
CLUSTER BY channel_id;

CREATE TABLE IF NOT EXISTS `clean.dim_channel` (
    channel_id STRING PRIMARY KEY NOT ENFORCED,
    channel_title STRING,
    channel_description STRING,
    published_at TIMESTAMP,
    custom_url STRING,
    country STRING,
    is_topic BOOLEAN,
    upload_id STRING,
    upload_long_id STRING,
    upload_short_id STRING,
    topic_categories ARRAY<STRING>,

    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS `clean.dim_video` (
    video_id STRING PRIMARY KEY NOT ENFORCED,
    video_title STRING,
    video_description STRING,
    channel_id STRING,
    published_at TIMESTAMP,

    category_id INTEGER,
    duration INTERVAL,
    has_caption BOOLEAN,
    tags ARRAY<STRING>,
    is_public BOOLEAN,
    stats_viewable BOOLEAN,
    have_comment BOOLEAN,

    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP,
    last_comment_synced_at TIMESTAMP
)
CLUSTER BY channel_id;

CREATE TABLE IF NOT EXISTS `clean.video_stats` (
    video_sk INT64 GENERATED ALWAYS AS IDENTITY(START WITH 1 INCREMENT BY 1) PRIMARY KEY NOT ENFORCED,
    video_id STRING,
    view_count INTEGER,
    like_count INTEGER,
    comment_count INTEGER,

    run_id STRING NOT NULL,
    created_at TIMESTAMP
)
PARTITION BY DATE(created_at);


CREATE TABLE IF NOT EXISTS `clean.comment` (
    comment_id STRING PRIMARY KEY NOT ENFORCED,
    parent_id STRING,
    video_id STRING,
    channel_id STRING,
    author_name STRING,
    comment_text STRING,
    published_at TIMESTAMP,
    like_count INTEGER, 
    reply_count INTEGER,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP,
    extracted_at TIMESTAMP, 
    ingestion_date DATE
)
PARTITION BY ingestion_date;