-- =============================================================================
-- Module: audit (audit_ prefix)
-- Owner:  audit/
-- Purpose: Hash-chained safety audit log, workflow audit log, access log, tombstones.
-- =============================================================================

CREATE TABLE audit_safety_events (
    event_id         TEXT        PRIMARY KEY,
    seq_no           BIGINT      GENERATED ALWAYS AS IDENTITY UNIQUE,
    case_id          TEXT,
    user_id          TEXT,
    checkpoint       TEXT,
    evaluation_id    TEXT,
    status           TEXT        NOT NULL,
    rule_set_version TEXT,
    payload_json     JSONB       NOT NULL,
    prev_hash        TEXT        NOT NULL,
    event_hash       TEXT        NOT NULL UNIQUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_safety_events_case ON audit_safety_events (case_id, seq_no ASC);

CREATE TABLE audit_workflow_events (
    workflow_event_id TEXT        PRIMARY KEY,
    request_id        TEXT        NOT NULL,
    case_id           TEXT,
    user_id           TEXT,
    event_type        TEXT        NOT NULL,
    actor_role        TEXT,
    payload_json      JSONB       NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_workflow_events_request ON audit_workflow_events (request_id);
CREATE INDEX idx_audit_workflow_events_case ON audit_workflow_events (case_id, created_at DESC);

CREATE TABLE audit_access_log (
    access_id     TEXT        PRIMARY KEY,
    actor_user_id TEXT        NOT NULL,
    actor_role    TEXT        NOT NULL,
    resource_type TEXT        NOT NULL,
    resource_id   TEXT,
    request_id    TEXT        NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_access_log_actor ON audit_access_log (actor_user_id, created_at DESC);

CREATE TABLE audit_tombstones (
    tombstone_id TEXT        PRIMARY KEY,
    entity_type  TEXT        NOT NULL CHECK (entity_type IN ('user', 'case')),
    entity_id    TEXT        NOT NULL,
    reason       TEXT        NOT NULL,
    event_hash   TEXT        NOT NULL,
    deleted_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_tombstones_entity ON audit_tombstones (entity_type, entity_id);
