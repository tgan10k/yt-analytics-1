MERGE `clean.dim_video` AS target
USING (
    WITH parsed AS (
        SELECT
            JSON_VALUE(video, '$.id') AS video_id,
            JSON_VALUE(video, '$.snippet.title') AS video_title,
            JSON_VALUE(video, '$.snippet.description') AS video_description,
            JSON_VALUE(video, '$.snippet.channelId') AS channel_id,
            SAFE_CAST(JSON_VALUE(video, '$.snippet.publishedAt') AS TIMESTAMP) AS published_at,
            SAFE_CAST(JSON_VALUE(video, '$.snippet.categoryId') AS INTEGER) AS category_id,
            SAFE_CAST(JSON_VALUE(video, '$.contentDetails.duration') AS INTERVAL) AS duration,
            SAFE_CAST(JSON_VALUE(video, '$.contentDetails.caption') AS BOOLEAN) AS has_caption,
            ARRAY(
                SELECT tag
                FROM UNNEST(JSON_VALUE_ARRAY(video, '$.snippet.tags')) AS tag
                ORDER BY tag
            ) AS tags,
            JSON_VALUE(video, '$.status.privacyStatus') = 'public' AS is_public,
            SAFE_CAST(JSON_VALUE(video, '$.status.publicStatsViewable') AS BOOLEAN) AS stats_viewable,
            SAFE_CAST(JSON_VALUE(video, '$.statistics.commentCount') AS INTEGER) > 0 AS have_comment,
            raw.extracted_at
        FROM `raw.raw_video` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS video
        WHERE raw.run_id = @run_id
    )
    SELECT
        video_id,
        video_title,
        video_description,
        channel_id,
        published_at,
        category_id,
        duration,
        has_caption,
        tags,
        is_public,
        stats_viewable,
        have_comment,
        extracted_at
    FROM parsed
    WHERE video_id IS NOT NULL
) AS source
ON source.video_id = target.video_id


WHEN MATCHED
    AND (
        source.extracted_at IS NULL 
        OR (
            source.extracted_at >= target.updated_at
            AND (
                source.video_title IS DISTINCT FROM target.video_title
                OR source.have_comment IS DISTINCT FROM target.have_comment
                OR source.video_description IS DISTINCT FROM target.video_description
                OR source.category_id IS DISTINCT FROM target.category_id
                OR source.duration IS DISTINCT FROM target.duration
                OR source.has_caption IS DISTINCT FROM target.has_caption
                OR TO_JSON_STRING(source.tags) IS DISTINCT FROM TO_JSON_STRING(target.tags)
        ))
    )
THEN
    UPDATE SET
        video_title = source.video_title,
        have_comment = source.have_comment,
        video_description = source.video_description,
        published_at = source.published_at,
        category_id = source.category_id,
        duration = source.duration,
        has_caption = source.has_caption,
        tags = source.tags,
        updated_at = CURRENT_TIMESTAMP()

WHEN NOT MATCHED THEN
    INSERT (
        video_id,
        video_title,
        video_description,
        channel_id,
        published_at,
        category_id,
        duration,
        has_caption,
        tags,
        is_public,
        stats_viewable,
        have_comment,
        created_at,
        updated_at
    )
    VALUES (
        source.video_id,
        source.video_title,
        source.video_description,
        source.channel_id,
        source.published_at,
        source.category_id,
        source.duration,
        source.has_caption,
        source.tags,
        source.is_public,
        source.stats_viewable,
        source.have_comment,
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP()
    );