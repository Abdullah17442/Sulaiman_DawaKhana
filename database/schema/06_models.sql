-- =============================================================================
-- Module: models (mdl_ prefix)
-- Owner:  models/
-- Purpose: Model registry state and de-identified shadow/evaluation runs.
-- =============================================================================

CREATE TABLE mdl_registry_entries (
    model_id                TEXT        NOT NULL,
    model_version           TEXT        NOT NULL,
    model_name              TEXT        NOT NULL,
    model_type              TEXT        NOT NULL,
    disease_pathway         TEXT        NOT NULL,
    input_type              TEXT        NOT NULL,
    status                  TEXT        NOT NULL CHECK (status IN (
                                            'development', 'staging', 'production',
                                            'disabled', 'unavailable'
                                        )),
    artifact_sha256         TEXT        NOT NULL,
    approved_for_production BOOLEAN     NOT NULL DEFAULT FALSE,
    approved_by             TEXT,
    approved_at             TIMESTAMPTZ,
    disabled_reason         TEXT,
    manifest_json           JSONB       NOT NULL,
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (model_id, model_version)
);

CREATE INDEX idx_mdl_registry_pathway_input
    ON mdl_registry_entries (disease_pathway, input_type, status);

CREATE TABLE mdl_shadow_runs (
    shadow_run_id TEXT        PRIMARY KEY,
    model_id      TEXT        NOT NULL,
    model_version TEXT        NOT NULL,
    case_id       TEXT        NOT NULL,
    assessment_id TEXT,
    input_type    TEXT        NOT NULL,
    outcome       TEXT        NOT NULL CHECK (outcome IN ('shadow', 'fallback', 'used', 'skipped')),
    raw_output    JSONB,
    duration_ms   INTEGER     CHECK (duration_ms IS NULL OR duration_ms >= 0),
    error_code    TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mdl_shadow_runs_model ON mdl_shadow_runs (model_id, created_at DESC);
