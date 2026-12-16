DECLARE latest_date DATE DEFAULT (
  SELECT MAX(period_end_date) 
  FROM `clean.artist_chart`
);

SELECT ac.chart_metric_id
FROM `clean.artist_chart` ac
LEFT JOIN `ops.artist_map` am
  ON ac.chart_metric_id = am.chart_metric_id
WHERE ac.period_end_date = latest_date
  AND am.chart_metric_id IS NULL;