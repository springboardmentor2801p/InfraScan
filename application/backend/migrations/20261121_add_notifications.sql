-- Add persisted, user-scoped in-app notifications. Safe to apply more than once.
BEGIN;
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    inspection_id INTEGER NULL REFERENCES uploaded_images(id) ON DELETE CASCADE,
    asset_id INTEGER NULL REFERENCES assets(id) ON DELETE CASCADE,
    event_key VARCHAR(160) NOT NULL UNIQUE,
    kind VARCHAR(48) NOT NULL,
    message VARCHAR(500) NOT NULL,
    read_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON notifications(user_id);
CREATE INDEX IF NOT EXISTS ix_notifications_inspection_id ON notifications(inspection_id);
CREATE INDEX IF NOT EXISTS ix_notifications_asset_id ON notifications(asset_id);
CREATE INDEX IF NOT EXISTS ix_notifications_created_at ON notifications(created_at);
COMMIT;
