MERGE `clean.video_stats` AS target
USING (
    WITH parsed AS (
        SELECT
            raw.run_id,
            JSON_VALUE(video, '$.id') AS video_id,
            SAFE_CAST(JSON_VALUE(video, '$.statistics.viewCount') AS INTEGER) AS view_count,
            SAFE_CAST(JSON_VALUE(video, '$.statistics.likeCount') AS INTEGER) AS like_count,
            SAFE_CAST(JSON_VALUE(video, '$.statistics.commentCount') AS INTEGER) AS comment_count            
        FROM `raw.raw_video` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS video
        WHERE raw.run_id = @run_id
    )
    SELECT
        run_id,
        video_id,
        view_count,
        like_count,
        comment_count
    FROM parsed
    WHERE video_id IS NOT NULL
) AS source
ON source.video_id = target.video_id
    AND source.run_id = target.run_id

WHEN NOT MATCHED THEN
    INSERT (
        video_id,
        view_count,
        like_count,
        comment_count,
        run_id,
        created_at
    )
    VALUES (
        source.video_id,
        source.view_count,
        source.like_count,
        source.comment_count,
        source.run_id,
        CURRENT_TIMESTAMP()
    );