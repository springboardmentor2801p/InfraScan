-- InfraScan assignment, engineering-review, and maintenance workflow support.
-- Apply only to an approved isolated validation database after a verified backup.
-- This migration preserves existing users, assets, inspections, images, and maintenance records.
BEGIN;

CREATE TABLE IF NOT EXISTS asset_assignments (
    id SERIAL PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    inspector_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assigned_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_asset_assignment_inspector UNIQUE (asset_id, inspector_user_id)
);

CREATE TABLE IF NOT EXISTS inspection_assignments (
    id SERIAL PRIMARY KEY,
    inspection_id INTEGER NOT NULL REFERENCES uploaded_images(id) ON DELETE CASCADE,
    inspector_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assigned_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_inspection_assignment_inspection UNIQUE (inspection_id)
);

CREATE TABLE IF NOT EXISTS engineering_reviews (
    id SERIAL PRIMARY KEY,
    inspection_id INTEGER NOT NULL REFERENCES uploaded_images(id) ON DELETE CASCADE,
    reviewer_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    decision VARCHAR(24) NOT NULL CHECK (decision IN ('Approved', 'Rejected', 'Requires Changes')),
    comments VARCHAR(4000) NULL,
    reviewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE uploaded_images
    ADD COLUMN IF NOT EXISTS parent_inspection_id INTEGER NULL;
ALTER TABLE maintenance_records
    ADD COLUMN IF NOT EXISTS assignee_user_id INTEGER NULL;
ALTER TABLE maintenance_records
    ADD COLUMN IF NOT EXISTS follow_up_inspection_id INTEGER NULL;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_uploaded_images_parent_inspection') THEN
        ALTER TABLE uploaded_images ADD CONSTRAINT fk_uploaded_images_parent_inspection
            FOREIGN KEY (parent_inspection_id) REFERENCES uploaded_images(id) ON DELETE SET NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_maintenance_assignee_user') THEN
        ALTER TABLE maintenance_records ADD CONSTRAINT fk_maintenance_assignee_user
            FOREIGN KEY (assignee_user_id) REFERENCES users(id) ON DELETE SET NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_maintenance_follow_up_inspection') THEN
        ALTER TABLE maintenance_records ADD CONSTRAINT fk_maintenance_follow_up_inspection
            FOREIGN KEY (follow_up_inspection_id) REFERENCES uploaded_images(id) ON DELETE SET NULL;
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS ix_asset_assignments_asset_id ON asset_assignments(asset_id);
CREATE INDEX IF NOT EXISTS ix_asset_assignments_inspector_user_id ON asset_assignments(inspector_user_id);
CREATE INDEX IF NOT EXISTS ix_inspection_assignments_inspection_id ON inspection_assignments(inspection_id);
CREATE INDEX IF NOT EXISTS ix_inspection_assignments_inspector_user_id ON inspection_assignments(inspector_user_id);
CREATE INDEX IF NOT EXISTS ix_engineering_reviews_inspection_id ON engineering_reviews(inspection_id);
CREATE INDEX IF NOT EXISTS ix_engineering_reviews_reviewer_user_id ON engineering_reviews(reviewer_user_id);
CREATE INDEX IF NOT EXISTS ix_engineering_reviews_reviewed_at ON engineering_reviews(reviewed_at);
CREATE INDEX IF NOT EXISTS ix_uploaded_images_parent_inspection_id ON uploaded_images(parent_inspection_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_assignee_user_id ON maintenance_records(assignee_user_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_follow_up_inspection_id ON maintenance_records(follow_up_inspection_id);

COMMIT;
