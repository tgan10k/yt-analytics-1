MERGE `clean.comment` AS target
USING (
    WITH parsed_thread AS (
        SELECT
            JSON_VALUE(thread, '$.id') AS thread_id,
            SAFE_CAST(JSON_VALUE(thread, '$.snippet.totalReplyCount') AS INTEGER) AS reply_count,
            JSON_QUERY(thread, '$.snippet.topLevelComment') AS top_comment,
            JSON_QUERY(thread, '$.replies') AS children_comments,
            raw.extracted_at,
            DATE(raw.ingested_at) AS ingestion_date
        FROM `raw.raw_comment` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS thread
        WHERE raw.run_id = @run_id
        QUALIFY ROW_NUMBER() OVER (PARTITION BY thread_id ORDER BY raw.extracted_at DESC) = 1
    ),
    parsed_top_comment AS (
        SELECT
            JSON_VALUE(top_comment, '$.id') AS comment_id,
            JSON_VALUE(top_comment, '$.snippet.parentId') AS parent_id,
            JSON_VALUE(top_comment, '$.snippet.videoId') AS video_id,
            JSON_VALUE(top_comment, '$.snippet.channelId') AS channel_id,
            JSON_VALUE(top_comment, '$.snippet.authorDisplayName') AS author_name,
            JSON_VALUE(top_comment, '$.snippet.textDisplay') AS comment_text,
            SAFE_CAST(JSON_VALUE(top_comment, '$.snippet.publishedAt') AS TIMESTAMP) AS published_at,
            SAFE_CAST(JSON_VALUE(top_comment, '$.snippet.likeCount') AS INTEGER) AS like_count,
            reply_count,
            extracted_at,
            ingestion_date
        FROM parsed_thread
    ),
    replied_thread AS (
        SELECT
            children_comments,
            extracted_at,
            ingestion_date
        FROM parsed_thread
        WHERE children_comments IS NOT NULL
    ),
    parsed_children_comments AS (
        SELECT
            JSON_VALUE(comment, '$.id') AS comment_id,
            JSON_VALUE(comment, '$.snippet.parentId') AS parent_id,
            JSON_VALUE(comment, '$.snippet.videoId') AS video_id,
            JSON_VALUE(comment, '$.snippet.channelId') AS channel_id,
            JSON_VALUE(comment, '$.snippet.authorDisplayName') AS author_name,
            JSON_VALUE(comment, '$.snippet.textDisplay') AS comment_text,
            SAFE_CAST(JSON_VALUE(comment, '$.snippet.publishedAt') AS TIMESTAMP) AS published_at,
            SAFE_CAST(JSON_VALUE(comment, '$.snippet.likeCount') AS INTEGER) AS like_count,
            0 AS reply_count,
            extracted_at,
            ingestion_date
        FROM replied_thread
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(children_comments, '$.comments')) AS comment
    )
    SELECT * FROM parsed_top_comment
    UNION ALL
    SELECT * FROM parsed_children_comments
) AS source
ON source.comment_id = target.comment_id

WHEN MATCHED
    AND (
        source.comment_text IS DISTINCT FROM target.comment_text
        OR source.like_count IS DISTINCT FROM target.like_count
        OR source.reply_count IS DISTINCT FROM target.reply_count
    )
THEN
    UPDATE SET
        comment_text = source.comment_text,
        like_count = source.like_count,
        reply_count = source.reply_count,
        updated_at = CURRENT_TIMESTAMP()


WHEN NOT MATCHED THEN
    INSERT (
        comment_id,
        parent_id,
        video_id,
        channel_id,
        author_name,
        comment_text,
        published_at,
        like_count,
        reply_count,
        extracted_at,
        ingestion_date,
        created_at,
        updated_at
    )
    VALUES (
        source.comment_id,
        source.parent_id,
        source.video_id,
        source.channel_id,
        source.author_name,
        source.comment_text,
        source.published_at,
        source.like_count,
        source.reply_count,
        source.extracted_at,
        source.ingestion_date,
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP()
    );