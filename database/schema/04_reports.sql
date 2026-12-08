-- =============================================================================
-- Module: reports (rpt_ prefix)
-- Owner:  reports/
-- Purpose: Uploaded medical reports and extracted/confirmed structured fields.
-- =============================================================================

CREATE TABLE rpt_reports (
    report_id         TEXT        PRIMARY KEY, -- opaque ID: rpt_...
    case_id           TEXT        NOT NULL,
    user_id           TEXT        NOT NULL,
    report_type       TEXT        NOT NULL CHECK (report_type IN (
                                      'lab', 'cbc', 'xray_report', 'ct_report',
                                      'blood_smear_report', 'other'
                                  )),
    status            TEXT        NOT NULL DEFAULT 'extracting'
                                  CHECK (status IN ('extracting', 'needs_confirmation', 'confirmed', 'failed')),
    original_filename TEXT,
    storage_key       TEXT,
    mime_type         TEXT,
    size_bytes        INTEGER     CHECK (size_bytes IS NULL OR size_bytes >= 0),
    raw_text          TEXT,
    error_code        TEXT,
    safety_snapshot   JSONB,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rpt_reports_case ON rpt_reports (case_id, created_at DESC);
CREATE INDEX idx_rpt_reports_user ON rpt_reports (user_id);

CREATE TABLE rpt_extracted_fields (
    field_id          TEXT        PRIMARY KEY,
    report_id         TEXT        NOT NULL REFERENCES rpt_reports(report_id) ON DELETE CASCADE,
    field_name        TEXT        NOT NULL,
    field_value       JSONB       NOT NULL,
    unit              TEXT,
    confidence        TEXT        CHECK (confidence IN ('low', 'medium', 'high')),
    source_span       TEXT,
    confirmed         BOOLEAN     NOT NULL DEFAULT FALSE,
    confirmed_value   JSONB,
    confirmed_unit    TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    confirmed_at      TIMESTAMPTZ
);

CREATE INDEX idx_rpt_extracted_fields_report ON rpt_extracted_fields (report_id);
