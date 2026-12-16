CREATE TABLE IF NOT EXISTS `ops.artist_map` (
    artist_sk INT64 GENERATED ALWAYS AS IDENTITY(START WITH 1 INCREMENT BY 1) PRIMARY KEY NOT ENFORCED,
    artist_name STRING NOT NULL,
    chart_metric_id INTEGER,
    amazon_id STRING,
    deezer_id STRING,
    instagram_id INTEGER,
    itunes_id INTEGER,
    spotify_id STRING,
    youtube_channel_id STRING,

    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS `ops.core_channel` (
    channel_id STRING PRIMARY KEY NOT ENFORCED, 
    channel_name STRING
);

CREATE TABLE IF NOT EXISTS `ops.tracking_channel` (
    run_id STRING,
    channel_id STRING PRIMARY KEY NOT ENFORCED,
    upload_long_id STRING,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    chart_expired_at DATE,
    is_core BOOLEAN,
    is_music_chart BOOLEAN,
    is_artist_chart BOOLEAN,
    is_topic BOOLEAN,
    needs_initial_sync BOOLEAN
);

CREATE OR REPLACE VIEW `ops.view_active_channel` AS (
    SELECT
        channel_id,
        upload_long_id,
        is_core,
        is_artist_chart,
        is_music_chart,
        needs_initial_sync,
        chart_expired_at
    FROM `ops.tracking_channel`
    WHERE is_topic IS NOT TRUE
        AND (
            is_core
            OR is_artist_chart
            OR is_music_chart
            OR chart_expired_at >= CURRENT_DATE()
        )
);


CREATE OR REPLACE VIEW `ops.view_active_video` AS (
    WITH chart_video AS (
        SELECT 
            video_id,
            TIMESTAMP_DIFF(MAX(MAX(period_end_date)) OVER(), MAX(period_end_date), DAY) AS out_days
        FROM `clean.music_chart`
        GROUP BY 1
        QUALIFY out_days <= 7
    ),
    active_channel AS (
        SELECT DISTINCT channel_id
        FROM `ops.view_active_channel`
    ),
    candidate_video AS (
        SELECT
            d.video_id,
            CASE
                WHEN c.out_days = 0
                    OR (
                        ch.channel_id IS NOT NULL
                        AND TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), d.published_at, DAY) <= 7
                    )
                    THEN 0
                ELSE 2
            END AS interval_days,
            c.video_id IS NOT NULL AS is_chart,
            d.last_comment_synced_at
        FROM `clean.dim_video` d
        LEFT JOIN chart_video AS c
            ON d.video_id = c.video_id
        LEFT JOIN active_channel ch
            ON ch.channel_id = d.channel_id
                AND d.category_id = 10
                AND d.published_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 14 DAY)
        WHERE (c.video_id IS NOT NULL OR ch.channel_id IS NOT NULL)
            AND d.have_comment
    )
    SELECT
        d.video_id,
        d.interval_days,
        d.is_chart,
        d.last_comment_synced_at
    FROM candidate_video d
    WHERE d.last_comment_synced_at IS NULL
        OR CURRENT_TIMESTAMP() >= TIMESTAMP_ADD(d.last_comment_synced_at, INTERVAL d.interval_days DAY)
);