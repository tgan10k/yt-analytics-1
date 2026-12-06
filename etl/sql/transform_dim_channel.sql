MERGE `clean.dim_channel` AS target
USING (
    WITH parsed AS (
        SELECT
            JSON_VALUE(channel, '$.id') AS channel_id,
            JSON_VALUE(channel, '$.snippet.title') AS channel_title,
            JSON_VALUE(channel, '$.snippet.description') AS channel_description,
            SAFE_CAST(JSON_VALUE(channel, '$.snippet.publishedAt') AS TIMESTAMP) AS published_at,
            JSON_VALUE(channel, '$.snippet.customUrl') AS custom_url,
            JSON_VALUE(channel, '$.snippet.country') AS country,
            JSON_VALUE(channel, '$.contentDetails.relatedPlaylists.uploads') AS upload_id,
            ARRAY(
                SELECT topic_id
                FROM UNNEST(JSON_VALUE_ARRAY(channel, '$.topicDetails.topicIds')) AS topic_id
                ORDER BY topic_id
            ) AS topic_categories,
            raw.extracted_at
        FROM `raw.raw_channel` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS channel
        WHERE raw.run_id = @run_id
    )
    SELECT
        channel_id,
        channel_title,
        channel_description,
        published_at,
        custom_url,
        country,
        upload_id,
        topic_categories,
        extracted_at
    FROM parsed
    WHERE channel_id IS NOT NULL
) AS source
ON source.channel_id = target.channel_id

-- Update changing channels
WHEN MATCHED
    AND source.extracted_at >= target.updated_at
    AND (
        TO_JSON_STRING(target.topic_categories) IS DISTINCT FROM TO_JSON_STRING(source.topic_categories)
        OR target.channel_description IS DISTINCT FROM source.channel_description
        OR target.channel_title IS DISTINCT FROM source.channel_title
        OR target.custom_url IS DISTINCT FROM source.custom_url
        OR target.country IS DISTINCT FROM source.country
    )
THEN
    UPDATE SET
        channel_title = source.channel_title,
        channel_description = source.channel_description,
        custom_url = source.custom_url,
        country = source.country,
        updated_at = CURRENT_TIMESTAMP(),
        topic_categories = source.topic_categories

-- Insert new channel
WHEN NOT MATCHED THEN
    INSERT (
        channel_id,
        channel_title,
        created_at,
        updated_at,
        channel_description,
        published_at,
        custom_url,
        country,
        is_topic,
        upload_id,
        upload_long_id,
        upload_short_id,
        topic_categories
    )
    VALUES (
        source.channel_id,
        source.channel_title,
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP(),
        source.channel_description,
        source.published_at,
        source.custom_url,
        source.country,
        ENDS_WITH(source.channel_title, "Topic"),
        source.upload_id,
        "UULF" || SUBSTR(source.upload_id, 3),
        "UUSH" || SUBSTR(source.upload_id, 3),
        source.topic_categories
    );