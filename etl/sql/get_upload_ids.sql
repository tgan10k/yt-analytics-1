SELECT 
    upload_long_id AS upload_id,
    needs_initial_sync
FROM `ops.view_active_channel`
ORDER BY 2 DESC