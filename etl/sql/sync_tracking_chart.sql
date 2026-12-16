MERGE `ops.tracking_channel` AS target
USING (
    SELECT DISTINCT channel_id
    FROM `clean.music_chart`
    WHERE channel_id IS NOT NULL 
        AND period_end_date = (
            SELECT MAX(period_end_date) 
            FROM `clean.music_chart`
        )
) AS source
ON target.channel_id = source.channel_id

# Existing channel enters/re-enters chart
WHEN MATCHED AND NOT is_music_chart THEN
    UPDATE SET
        run_id = @run_id,
        is_music_chart = TRUE,
        chart_expired_at = NULL,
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
        FALSE,
        TRUE,
        NULL,
        TRUE
    )

# Existing channel leaves chart
WHEN NOT MATCHED BY SOURCE
    AND target.is_music_chart 
THEN
    UPDATE SET
        run_id = @run_id,
        is_music_chart = FALSE,
        chart_expired_at = DATE_ADD(CURRENT_DATE(), INTERVAL 30 DAY),
        updated_at = CURRENT_TIMESTAMP();
