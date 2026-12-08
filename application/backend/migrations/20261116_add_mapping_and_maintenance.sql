-- Optional coordinates preserve all existing assets; no coordinates are inferred.
ALTER TABLE assets
    ADD COLUMN IF NOT EXISTS latitude DOUBLE PRECISION NULL,
    ADD COLUMN IF NOT EXISTS longitude DOUBLE PRECISION NULL,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NULL;

-- Maintenance plans are linked to assets and optionally to one source inspection.
CREATE TABLE IF NOT EXISTS maintenance_records (
    id SERIAL PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    inspection_id INTEGER NULL REFERENCES uploaded_images(id),
    priority VARCHAR(32) NOT NULL,
    priority_score INTEGER NULL,
    priority_reasons JSON NULL,
    provisional BOOLEAN NOT NULL DEFAULT TRUE,
    recommendation VARCHAR(500) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    scheduled_at TIMESTAMPTZ NULL,
    completed_at TIMESTAMPTZ NULL,
    notes VARCHAR(2000) NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_maintenance_asset_inspection UNIQUE (asset_id, inspection_id)
);

CREATE INDEX IF NOT EXISTS ix_maintenance_records_asset_id ON maintenance_records(asset_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_inspection_id ON maintenance_records(inspection_id);
CREATE INDEX IF NOT EXISTS ix_maintenance_records_status ON maintenance_records(status);
