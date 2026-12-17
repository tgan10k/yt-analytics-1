SELECT video_id
FROM `clean.dim_video` v
WHERE EXISTS (
        SELECT 1
        FROM `ops.view_active_channel` c
        WHERE c.channel_id = v.channel_id
    )
    AND (
        published_at IS NULL
        OR published_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 365 DAY)
    )
UNION DISTINCT
SELECT video_id
FROM `clean.music_chart`
WHERE period_end_date = (
    SELECT MAX(period_end_date)
    FROM `clean.music_chart`
);