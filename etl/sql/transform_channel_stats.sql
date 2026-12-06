MERGE `clean.channel_stats` AS target
USING (
    WITH parsed AS (
        SELECT
            raw.run_id,
            raw.extracted_at,
            JSON_VALUE(channel, '$.id') AS channel_id,
            SAFE_CAST(JSON_VALUE(channel, '$.statistics.viewCount') AS INTEGER) AS view_count,
            SAFE_CAST(JSON_VALUE(channel, '$.statistics.subscriberCount') AS INTEGER) AS subcriber_count,
            SAFE_CAST(JSON_VALUE(channel, '$.statistics.videoCount') AS INTEGER) AS video_count,
            ENDS_WITH(JSON_VALUE(channel, '$.snippet.title'), "Topic") AS is_topic
        FROM `raw.raw_channel` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS channel
        WHERE raw.run_id = @run_id
    )
    SELECT
        run_id,
        extracted_at,
        channel_id,
        view_count,
        subcriber_count,
        video_count,
        is_topic
    FROM parsed
    WHERE channel_id IS NOT NULL
        AND is_topic IS NOT TRUE
) AS source
ON source.channel_id = target.channel_id
    AND source.run_id = target.run_id

-- Insert new channel stats
WHEN NOT MATCHED THEN
    INSERT (
        run_id,
        created_at,
        extracted_at,
        channel_id,
        view_count,
        subcriber_count,
        video_count
    )
    VALUES (
        source.run_id,
        CURRENT_TIMESTAMP(),
        source.extracted_at,
        source.channel_id,
        source.view_count,
        source.subcriber_count,
        source.video_count
    );