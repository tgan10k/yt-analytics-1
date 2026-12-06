MERGE `ops.tracking_channel` AS target
USING (
    SELECT DISTINCT channel_id
    FROM `clean.music_chart`
    WHERE channel_id IS NOT NULL 
) AS source
ON target.channel_id = source.channel_id

# Existing channel enters/re-enters chart
WHEN MATCHED AND NOT is_chart THEN
    UPDATE SET
        run_id = @run_id,
        is_chart = TRUE,
        chart_expired_at = NULL,
        updated_at = CURRENT_TIMESTAMP()

# New channel
WHEN NOT MATCHED BY TARGET THEN
    INSERT (
        run_id,
        channel_id,
        created_at,
        updated_at,
        chart_expired_at,
        is_core,
        is_chart,
        is_topic
    )
    VALUES (
        @run_id,
        source.channel_id,
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP(),
        NULL,
        FALSE,
        TRUE,
        NULL
    )

# Existing channel leaves chart
WHEN NOT MATCHED BY SOURCE
    AND target.is_chart 
THEN
    UPDATE SET
        run_id = @run_id,
        is_chart = FALSE,
        chart_expired_at = DATE_ADD(CURRENT_DATE(), INTERVAL 30 DAY),
        updated_at = CURRENT_TIMESTAMP();
