CREATE SCHEMA IF NOT EXISTS `ops`
OPTIONS (description = 'Operation dataset');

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
    is_chart BOOLEAN,
    is_topic BOOLEAN,
    needs_initial_sync BOOLEAN
);

CREATE OR REPLACE VIEW `ops.view_active_channel` AS (
    SELECT
        channel_id,
        upload_long_id,
        is_core,
        is_chart,
        needs_initial_sync,
        chart_expired_at
    FROM `ops.tracking_channel`
    WHERE is_topic IS NOT TRUE
        AND (
            is_core
            OR is_chart
            OR chart_expired_at >= CURRENT_DATE()
        )
);

CREATE OR REPLACE VIEW `ops.view_comment_video` AS (
    WITH chart_video AS (
        SELECT DISTINCT video_id
        FROM `clean.music_chart`
        WHERE chart_published_at = (
            SELECT MAX(chart_published_at)
            FROM `clean.music_chart`
        )
    ),
    recent_video AS (
        SELECT DISTINCT v.video_id
        FROM `clean.dim_video` v
        JOIN `ops.view_active_channel` ch
            ON v.channel_id = ch.channel_id
        WHERE v.published_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP, INTERVAL 7 DAY)
            AND v.category_id = 10
    ),
    combined_video AS(
        SELECT 
            video_id, 
            TRUE AS is_chart,
            FALSE AS is_recent
        FROM chart_video
        UNION ALL
        SELECT 
            video_id, 
            FALSE AS is_chart,
            TRUE AS is_recent
        FROM recent_video
    )
    SELECT
        video_id,
        LOGICAL_OR(is_chart) AS is_chart,
        LOGICAL_OR(is_recent) AS is_recent,
    FROM combined_video
    GROUP BY 1
);