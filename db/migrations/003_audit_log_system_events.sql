-- Allow system events (cron jobs) to write to admin_audit_log without
-- pretending to be a real admin. admin_id NULL means "system".

ALTER TABLE admin_audit_log
    ALTER COLUMN admin_id DROP NOT NULL;
