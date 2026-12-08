-- Backward-compatible, idempotent storage for structured inspection results.
-- Existing rows remain valid because the new field is nullable.
ALTER TABLE uploaded_images
    ADD COLUMN IF NOT EXISTS analysis_json JSON;
