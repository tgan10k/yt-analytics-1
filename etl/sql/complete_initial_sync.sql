UPDATE `ops.tracking_channel`
SET needs_initial_sync = FALSE
WHERE needs_initial_sync = TRUE