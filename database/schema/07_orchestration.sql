-- =============================================================================
-- Module: orchestration (orch_ prefix)
-- Owner:  orchestration/
-- Purpose: Multi-agent assessments and per-checkpoint step execution logs.
-- =============================================================================

CREATE TABLE orch_assessments (
    assessment_id   TEXT        PRIMARY KEY, -- opaque ID: asm_...
    case_id         TEXT        NOT NULL,
    user_id         TEXT        NOT NULL,
    pathway_hint    TEXT        CHECK (pathway_hint IN (
                                    'diabetes', 'lung_cancer', 'dengue',
                                    'malaria', 'covid19', 'pneumonia'
                                )),
    status          TEXT        NOT NULL CHECK (status IN ('running', 'blocked', 'completed', 'failed')),
    safety_status   TEXT        NOT NULL CHECK (safety_status IN ('matched', 'needs_clarification', 'no_match', 'engine_unavailable')),
    next_action     TEXT        NOT NULL CHECK (next_action IN ('show_urgent_message', 'show_urgent_message_and_retry', 'answer_clarification', 'continue')),
    safety_snapshot JSONB       NOT NULL,
    guidance_json   JSONB,
    request_id      TEXT        NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ
);

CREATE INDEX idx_orch_assessments_case ON orch_assessments (case_id, created_at DESC);
CREATE INDEX idx_orch_assessments_user ON orch_assessments (user_id);

CREATE TABLE orch_assessment_steps (
    step_id       TEXT        PRIMARY KEY,
    assessment_id TEXT        NOT NULL REFERENCES orch_assessments(assessment_id) ON DELETE CASCADE,
    step_order    INTEGER     NOT NULL CHECK (step_order >= 1),
    step_name     TEXT        NOT NULL,
    checkpoint    TEXT        NOT NULL,
    outcome       TEXT        NOT NULL CHECK (outcome IN ('ok', 'blocked', 'service_error', 'skipped')),
    error_code    TEXT,
    duration_ms   INTEGER     CHECK (duration_ms IS NULL OR duration_ms >= 0),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (assessment_id, step_order)
);
