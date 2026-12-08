-- Reconcile the existing InfraScan database with the current SQLAlchemy models.
-- Take and verify a database backup before applying this migration.
-- This migration only adds schema support and preserves existing records.
BEGIN;

-- Core schema extensions.
ALTER TABLE users ALTER COLUMN role TYPE VARCHAR(40);

ALTER TABLE assets
    ADD COLUMN IF NOT EXISTS latitude DOUBLE PRECISION NULL,
    ADD COLUMN IF NOT EXISTS longitude DOUBLE PRECISION NULL,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NULL;

ALTER TABLE uploaded_images
    ADD COLUMN IF NOT EXISTS analysis_json JSON NULL,
    ADD COLUMN IF NOT EXISTS parent_inspection_id INTEGER NULL;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_uploaded_images_parent_inspection') THEN
        ALTER TABLE uploaded_images ADD CONSTRAINT fk_uploaded_images_parent_inspection
            FOREIGN KEY (parent_inspection_id) REFERENCES uploaded_images(id) ON DELETE SET NULL;
    END IF;
END $$;

-- Role administration and audit history.
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    actor_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(80) NOT NULL,
    target_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    details JSON NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Explicit work assignment and engineering review.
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
    decision VARCHAR(24) NOT NULL,
    comments VARCHAR(4000) NULL,
    reviewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS maintenance_records (
    id SERIAL PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    inspection_id INTEGER NULL REFERENCES uploaded_images(id),
    assignee_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    follow_up_inspection_id INTEGER NULL REFERENCES uploaded_images(id) ON DELETE SET NULL,
    priority VARCHAR(32) NOT NULL,
    priority_score INTEGER NULL,
    priority_reasons JSON NULL,
    provisional BOOLEAN NOT NULL DEFAULT TRUE,
    recommendation VARCHAR(500) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    scheduled_at TIMESTAMPTZ NULL,
    completed_at TIMESTAMPTZ NULL,
    notes VARCHAR(2000) NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_maintenance_asset_inspection UNIQUE (asset_id, inspection_id)
);

-- Bring forward installations where the maintenance table predates assignments.
ALTER TABLE maintenance_records
    ADD COLUMN IF NOT EXISTS assignee_user_id INTEGER NULL,
    ADD COLUMN IF NOT EXISTS follow_up_inspection_id INTEGER NULL;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_maintenance_assignee_user') THEN
        ALTER TABLE maintenance_records ADD CONSTRAINT fk_maintenance_assignee_user
            FOREIGN KEY (assignee_user_id) REFERENCES users(id) ON DELETE SET NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_maintenance_follow_up_inspection') THEN
        ALTER TABLE maintenance_records ADD CONSTRAINT fk_maintenance_follow_up_inspection
            FOREIGN KEY (follow_up_inspection_id) REFERENCES uploaded_images(id) ON DELETE SET NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_maintenance_asset_inspection') THEN
        ALTER TABLE maintenance_records ADD CONSTRAINT uq_maintenance_asset_inspection UNIQUE (asset_id, inspection_id);
    END IF;
END $$;

-- Match the model's explicit indexes, including indexes on primary keys.
CREATE INDEX IF NOT EXISTS ix_uploaded_images_parent_inspection_id ON uploaded_images(parent_inspection_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_id ON audit_logs(id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_actor_user_id ON audit_logs(actor_user_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS ix_audit_logs_target_user_id ON audit_logs(target_user_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs(created_at);
CREATE INDEX IF NOT EXISTS ix_asset_assignments_id ON asset_assignments(id);
CREATE INDEX IF NOT EXISTS ix_asset_assignments_asset_id ON asset_assignments(asset_id);
CREATE INDEX IF NOT EXISTS ix_asset_assignments_inspector_user_id ON asset_assignments(inspector_user_id);
CREATE INDEX IF NOT EXISTS ix_inspection_assignments_id ON inspection_assignments(id);
CREATE INDEX IF NOT EXISTS ix_inspection_assignments_inspection_id ON inspection_assignments(inspection_id);
CREATE INDEX IF NOT EXISTS ix_inspection_assignments_inspector_user_id ON inspection_assignments(inspector_user_id);
CREATE INDEX IF NOT EXISTS ix_engineering_reviews_id ON engineering_reviews(id);
CREATE INDEX IF NOT EXISTS ix_engineering_reviews_inspection_id ON engineering_reviews(inspection_id);
CREATE INDEX IF NOT EXISTS ix_engineering_reviews_reviewer_user_id ON engineering_reviews(reviewer_user_id);
CREATE INDEX IF NOT EXISTS ix_engineering_reviews_reviewed_at ON engineering_reviews(reviewed_at);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_id ON maintenance_records(id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_asset_id ON maintenance_records(asset_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_inspection_id ON maintenance_records(inspection_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_assignee_user_id ON maintenance_records(assignee_user_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_follow_up_inspection_id ON maintenance_records(follow_up_inspection_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_status ON maintenance_records(status);

COMMIT;
