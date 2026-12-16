MERGE `clean.music_chart` AS target
USING (
    WITH parsed AS (
        SELECT
            raw.run_id,
            raw.source,
            DATE(SAFE_CAST(JSON_VALUE(video, '$.snippet.publishedAt') AS TIMESTAMP)) AS chart_published_date,
            raw.extracted_at AS extracted_at,

            SAFE_CAST(JSON_VALUE(video, '$.snippet.position') AS INTEGER) + 1 AS rank,
            JSON_VALUE(video, '$.contentDetails.videoId') AS video_id,
            JSON_VALUE(video, '$.snippet.title') AS video_title,
            JSON_VALUE(video, '$.snippet.videoOwnerChannelId') AS channel_id,
            SAFE_CAST(JSON_VALUE(video, '$.contentDetails.videoPublishedAt') AS TIMESTAMP) AS published_at,
        FROM `raw.raw_music_chart` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.items')) AS video
        WHERE raw.run_id = @run_id
    )
    SELECT
        run_id,
        source,
        chart_published_date,
        extracted_at,

        rank, 
        video_id,
        video_title,
        channel_id,
        published_at
    FROM parsed
    WHERE video_id IS NOT NULL
) AS source
ON target.chart_published_date = source.chart_published_date
    
WHEN NOT MATCHED 
THEN
    INSERT (
        run_id,
        source,
        chart_published_date,
        period_end_date,
        extracted_at,
        created_at,

        rank, 
        video_id,
        video_title,
        channel_id,
        published_at
    )
    VALUES (
        source.run_id,
        source.source,
        source.chart_published_date,
        DATE_SUB(source.chart_published_date, INTERVAL 4 DAY),
        source.extracted_at,
        CURRENT_TIMESTAMP(),

        source.rank, 
        source.video_id,
        source.video_title,
        source.channel_id,
        source.published_at
    );