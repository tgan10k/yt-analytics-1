MERGE `clean.dim_video` AS target
USING (
    WITH parsed AS (
        SELECT
            JSON_VALUE(video, '$.contentDetails.videoId') AS video_id,
            JSON_VALUE(video, '$.snippet.channelId') AS channel_id
        FROM `raw.raw_init_video` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS video
        WHERE raw.run_id = @run_id
    )
    SELECT
        video_id,
        channel_id
    FROM parsed
    WHERE video_id IS NOT NULL
) AS source
ON source.video_id = target.video_id

WHEN NOT MATCHED THEN
    INSERT (
        video_id,
        channel_id,
        created_at,
        updated_at
    )
    VALUES (
        source.video_id,
        source.channel_id,
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP()
    );