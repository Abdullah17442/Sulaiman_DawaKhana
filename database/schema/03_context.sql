-- =============================================================================
-- Module: context (ctx_ prefix)
-- Owner:  context/
-- Purpose: Confirmed/proposed user facts, past-case summaries, per-agent state.
-- =============================================================================

CREATE TABLE ctx_user_facts (
    fact_id           TEXT        PRIMARY KEY, -- opaque ID: fact_...
    user_id           TEXT        NOT NULL,
    kind              TEXT        NOT NULL CHECK (kind IN (
                                      'demographic', 'population', 'condition_history',
                                      'lifestyle', 'preference'
                                  )),
    fact_key          TEXT        NOT NULL,
    fact_value        JSONB       NOT NULL,
    status            TEXT        NOT NULL CHECK (status IN ('proposed', 'confirmed', 'rejected')),
    proposed_by       TEXT,
    source_case_id    TEXT,
    source_message_id TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    confirmed_at      TIMESTAMPTZ,
    rejected_at       TIMESTAMPTZ
);

CREATE INDEX idx_ctx_user_facts_user_status ON ctx_user_facts (user_id, status);

CREATE TABLE ctx_case_summaries (
    case_id           TEXT        PRIMARY KEY, -- opaque ID: case_...
    user_id           TEXT        NOT NULL,
    summary_text      TEXT        NOT NULL,
    generated_by      TEXT        NOT NULL DEFAULT 'template'
                                  CHECK (generated_by = 'template'),
    closed_at         TIMESTAMPTZ NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_ctx_case_summaries_user_closed
    ON ctx_case_summaries (user_id, closed_at DESC);

CREATE TABLE ctx_agent_states (
    user_id           TEXT        NOT NULL,
    case_id           TEXT        NOT NULL,
    agent_name        TEXT        NOT NULL,
    agent_version     TEXT        NOT NULL,
    state_version     INTEGER     NOT NULL DEFAULT 1 CHECK (state_version >= 1),
    state_json        JSONB       NOT NULL DEFAULT '{}'::jsonb,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, case_id, agent_name)
);

CREATE INDEX idx_ctx_agent_states_case ON ctx_agent_states (user_id, case_id);
