-- =============================================================================
-- Module: summary (sum_ prefix)
-- Owner:  summary/
-- Purpose: Doctor-ready JSON and PDF case summaries.
-- =============================================================================

CREATE TABLE sum_doctor_summaries (
    summary_id       TEXT        PRIMARY KEY, -- opaque ID: sum_...
    case_id          TEXT        NOT NULL,
    user_id          TEXT        NOT NULL,
    status           TEXT        NOT NULL DEFAULT 'building'
                                 CHECK (status IN ('building', 'ready', 'failed')),
    summary_json     JSONB,
    pdf_storage_key  TEXT,
    rule_set_version TEXT        NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ready_at         TIMESTAMPTZ
);

CREATE INDEX idx_sum_doctor_summaries_case ON sum_doctor_summaries (case_id, created_at DESC);
CREATE INDEX idx_sum_doctor_summaries_user ON sum_doctor_summaries (user_id);
