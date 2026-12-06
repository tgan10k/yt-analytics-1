MERGE `ops.tracking_channel` AS target
USING (
    WITH parsed AS (
        SELECT
            JSON_VALUE(channel, '$.id') AS channel_id,
            JSON_VALUE(channel, '$.snippet.title') AS channel_title
        FROM `raw.raw_channel` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS channel
        WHERE raw.run_id = @run_id
    )
    SELECT
        channel_id,
        ENDS_WITH(channel_title, "Topic") AS is_topic
    FROM parsed
) AS source
ON target.channel_id = source.channel_id

WHEN MATCHED 
    AND target.is_topic IS NULL
THEN
    UPDATE SET
        is_topic = source.is_topic
