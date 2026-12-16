MERGE `ops.artist_map` AS target
USING (
    WITH parsed AS (
        SELECT
            JSON_VALUE(artist, '$.artist_name') AS artist_name,
            SAFE_CAST(JSON_VALUE(artist, '$.chartmetric_id') AS INTEGER) AS chart_metric_id,
            JSON_VALUE(artist, '$.amazon_artist_id') AS amazon_id,
            JSON_VALUE(artist, '$.deezer_artist_id') AS deezer_id,
            SAFE_CAST(JSON_VALUE(artist, '$.instagram_id') AS INTEGER) AS instagram_id,
            SAFE_CAST(JSON_VALUE(artist, '$.itunes_artist_id') AS INTEGER) AS itunes_id,
            JSON_VALUE(artist, '$.spotify_artist_id') AS spotify_id,
            JSON_VALUE(artist, '$.youtube_channel_id') AS youtube_channel_id
        FROM `raw.raw_artist_map` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.obj')) AS artist
        WHERE raw.run_id = @run_id
    )
    SELECT
        artist_name,
        chart_metric_id,
        amazon_id,
        deezer_id,
        instagram_id,
        itunes_id,
        spotify_id,
        youtube_channel_id
    FROM parsed
    WHERE chart_metric_id IS NOT NULL
) AS source
ON target.chart_metric_id = source.chart_metric_id

WHEN MATCHED
    AND (
        source.amazon_id IS DISTINCT FROM target.amazon_id
        OR source.deezer_id IS DISTINCT FROM target.deezer_id
        OR source.instagram_id IS DISTINCT FROM target.instagram_id
        OR source.itunes_id IS DISTINCT FROM target.itunes_id
        OR source.spotify_id IS DISTINCT FROM target.spotify_id
        OR source.youtube_channel_id IS DISTINCT FROM target.youtube_channel_id
    )
THEN
    UPDATE SET
        amazon_id = source.amazon_id,
        deezer_id = source.deezer_id,
        instagram_id = source.instagram_id,
        itunes_id = source.itunes_id,
        spotify_id = source.spotify_id,
        youtube_channel_id = source.youtube_channel_id,
        updated_at = CURRENT_TIMESTAMP()

WHEN NOT MATCHED THEN
    INSERT (
        artist_name,
        chart_metric_id,
        amazon_id,
        deezer_id,
        instagram_id,
        itunes_id,
        spotify_id,
        youtube_channel_id,
        created_at,
        updated_at
    )
    VALUES (
        source.artist_name,
        source.chart_metric_id,
        source.amazon_id,
        source.deezer_id,
        source.instagram_id,
        source.itunes_id,
        source.spotify_id,
        source.youtube_channel_id,
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP()
    );