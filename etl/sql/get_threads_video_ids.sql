SELECT
    video_id,
    last_comment_synced_at IS NULL AS needs_initial_sync,
    CASE
        WHEN last_comment_synced_at IS NULL
            THEN @init_relv_cnt --200
        WHEN is_chart
            THEN @chart_relv_cnt --0
        ELSE @recent_relv_cnt  --0
    END AS relv_comments,
    CASE
        WHEN last_comment_synced_at IS NULL
            THEN @init_latest_cnt --300
        WHEN is_chart
            THEN @chart_latest_cnt --200
        ELSE @recent_latest_cnt --100
    END AS latest_comments
FROM `ops.view_active_video`
ORDER BY 2 DESC