-- =============================================================================
-- Module: imaging (img_ prefix)
-- Owner:  imaging/
-- Purpose: Uploaded medical images and image quality check metadata.
-- =============================================================================

CREATE TABLE img_images (
    image_id          TEXT        PRIMARY KEY, -- opaque ID: img_...
    case_id           TEXT        NOT NULL,
    user_id           TEXT        NOT NULL,
    image_type        TEXT        NOT NULL CHECK (image_type IN ('chest_xray', 'ct_slice', 'blood_smear')),
    original_filename TEXT,
    storage_key       TEXT        NOT NULL,
    mime_type         TEXT        NOT NULL CHECK (mime_type IN ('image/png', 'image/jpeg')),
    size_bytes        INTEGER     NOT NULL CHECK (size_bytes >= 0),
    quality_status    TEXT        NOT NULL DEFAULT 'unknown'
                                  CHECK (quality_status IN ('acceptable', 'retake_requested', 'unknown')),
    quality_reasons   JSONB       NOT NULL DEFAULT '[]'::jsonb,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_img_images_case ON img_images (case_id, created_at DESC);
CREATE INDEX idx_img_images_user ON img_images (user_id);
