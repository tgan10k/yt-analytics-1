MERGE `clean.artist_chart` AS target
USING (
    WITH parsed AS (
        SELECT
            raw.run_id,
            raw.source,
            DATE(SAFE_CAST(JSON_VALUE(artist, '$.added_at') AS TIMESTAMP)) AS period_end_date,
            raw.extracted_at AS extracted_at,

            JSON_VALUE(artist, '$.name') AS artist_name,
            SAFE_CAST(JSON_VALUE(artist, '$.cm_artist') AS INTEGER) AS chart_metric_id,
            SAFE_CAST(JSON_VALUE(artist, '$.position') AS INTEGER) AS rank,
            SAFE_CAST(JSON_VALUE(artist, '$.pre_rank') AS INTEGER) AS pre_rank,
            SAFE_CAST(JSON_VALUE(artist, '$.peak_rank') AS INTEGER) AS peak_rank,
            SAFE_CAST(JSON_VALUE(artist, '$.peak_date') AS DATE) AS peak_date,
            SAFE_CAST(JSON_VALUE(artist, '$.view_count') AS INTEGER) AS view_count,
            JSON_VALUE(artist, '$.country') AS country
        FROM `raw.raw_artist_chart` AS raw
        CROSS JOIN UNNEST(JSON_QUERY_ARRAY(raw.payload, '$.obj.data')) AS artist
        WHERE raw.run_id = @run_id
    )
    SELECT
        run_id,
        source,
        period_end_date,
        extracted_at,

        rank,
        artist_name,
        chart_metric_id,
        pre_rank,
        peak_rank,
        peak_date,
        view_count,
        country
    FROM parsed
    WHERE chart_metric_id IS NOT NULL
) AS source
ON target.period_end_date = source.period_end_date
    
WHEN NOT MATCHED 
THEN
    INSERT (
        run_id,
        source,
        period_end_date,
        extracted_at,
        created_at,

        rank,
        artist_name,
        chart_metric_id,
        pre_rank,
        peak_rank,
        peak_date,
        view_count,
        country
    )
    VALUES (
        source.run_id,
        source.source,
        source.period_end_date,
        source.extracted_at,
        CURRENT_TIMESTAMP(),

        source.rank,
        source.artist_name,
        source.chart_metric_id,
        source.pre_rank,
        source.peak_rank,
        source.peak_date,
        source.view_count,
        source.country
    );