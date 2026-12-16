MERGE `ops.tracking_channel` AS target
USING (
    SELECT DISTINCT channel_id
    FROM `ops.core_channel`
    WHERE channel_id IS NOT NULL 
) AS source
ON target.channel_id = source.channel_id

# Existing channel enters/re-enters core
WHEN MATCHED AND NOT is_core THEN
    UPDATE SET
        run_id = @run_id,
        is_core = TRUE,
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
        TRUE,
        FALSE,
        FALSE,
        NULL,
        TRUE
    )

# Existing channel leaves core
WHEN NOT MATCHED BY SOURCE
    AND target.is_core 
THEN
    UPDATE SET
        run_id = @run_id,
        is_core = FALSE,
        updated_at = CURRENT_TIMESTAMP();
