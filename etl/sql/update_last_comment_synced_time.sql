UPDATE `clean.dim_video` d
SET last_comment_synced_at = @last_comment_synced_at
FROM `ops.view_active_video` a
WHERE d.video_id = a.video_id