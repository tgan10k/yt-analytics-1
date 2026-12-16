MERGE `ops.tracking_channel` AS target
USING (
    WITH latest_chart AS (
        SELECT chart_metric_id
        FROM `clean.artist_chart`
        WHERE chart_metric_id IS NOT NULL 
            AND period_end_date = (
                SELECT MAX(period_end_date) 
                FROM `clean.music_chart`
            )
    )
    SELECT am.youtube_channel_id AS channel_id
    FROM latest_chart ch
    JOIN `ops.artist_map` am
        ON ch.chart_metric_id = am.chart_metric_id
) AS source
ON target.channel_id = source.channel_id

# Existing channel enters/re-enters core
WHEN MATCHED AND NOT is_artist_chart THEN
    UPDATE SET
        run_id = @run_id,
        is_artist_chart = TRUE,
        updated_at = CURRENT_TIMESTAMP()

# New channel
WHEN NOT MATCHED BY TARGET THEN
    INSERT (
        run_id,
        channel_id,
        upload_long_id,
        created_at,
        updated_at,
        chart_expired_at,
        is_core,
        is_artist_chart,
        is_music_chart,
        is_topic,
        needs_initial_sync
    )
    VALUES (
        @run_id,
        source.channel_id,
        "UULF" || SUBSTR(source.channel_id, 3),
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP(),
        NULL,
        FALSE,
        TRUE,
        FALSE,
        NULL,
        TRUE
    )

# Existing channel leaves core
WHEN NOT MATCHED BY SOURCE
    AND target.is_artist_chart 
THEN
    UPDATE SET
        run_id = @run_id,
        is_artist_chart = FALSE,
        updated_at = CURRENT_TIMESTAMP();