-- =============================================================================
-- Module: cases (cases_ prefix)
-- Owner:  cases/
-- Purpose: Cases, turns, append-only chat history, structured intake values.
-- =============================================================================

CREATE TABLE cases_cases (
    case_id                           TEXT        PRIMARY KEY, -- opaque ID: case_...
    user_id                           TEXT        NOT NULL,    -- owned by usr_... (module boundary: no FK to plat_users)
    title                             TEXT,                    -- first 60 chars of first message
    status                            TEXT        NOT NULL DEFAULT 'open'
                                                  CHECK (status IN ('open', 'closed', 'deleted')),
    language                          TEXT        NOT NULL DEFAULT 'en'
                                                  CHECK (language IN ('en', 'ur')),
    country                           CHAR(2),                 -- ISO 3166-1 alpha-2 or NULL
    consent_data_processing           BOOLEAN     NOT NULL CHECK (consent_data_processing = TRUE),
    consent_external_model_processing BOOLEAN     NOT NULL DEFAULT FALSE,
    latest_safety_status              TEXT        CHECK (latest_safety_status IN ('matched', 'needs_clarification', 'no_match', 'engine_unavailable')),
    latest_evaluation_id              TEXT,
    created_at                        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_activity_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at                         TIMESTAMPTZ,
    deleted_at                        TIMESTAMPTZ
);

CREATE INDEX idx_cases_cases_user_activity
    ON cases_cases (user_id, last_activity_at DESC);

CREATE TABLE cases_turns (
    turn_id          TEXT        PRIMARY KEY, -- opaque ID: turn_...
    case_id          TEXT        NOT NULL REFERENCES cases_cases(case_id) ON DELETE CASCADE,
    user_id          TEXT        NOT NULL,
    turn_number      INTEGER     NOT NULL CHECK (turn_number >= 1),
    checkpoint       TEXT        NOT NULL CHECK (checkpoint IN (
                                     'first_message', 'new_answer',
                                     'report_text_extracted', 'report_detail_extracted',
                                     'before_medical_search', 'before_llm',
                                     'before_disease_model', 'before_final_explanation',
                                     'before_guidance'
                                 )),
    safety_status    TEXT        NOT NULL CHECK (safety_status IN ('matched', 'needs_clarification', 'no_match', 'engine_unavailable')),
    next_action      TEXT        NOT NULL CHECK (next_action IN ('show_urgent_message', 'show_urgent_message_and_retry', 'answer_clarification', 'continue')),
    evaluation_id    TEXT        NOT NULL,
    safety_snapshot  JSONB       NOT NULL,
    request_id       TEXT        NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (case_id, turn_number)
);

CREATE INDEX idx_cases_turns_case_created ON cases_turns (case_id, created_at ASC);

CREATE TABLE cases_messages (
    message_id       TEXT        PRIMARY KEY, -- opaque ID: msg_...
    case_id          TEXT        NOT NULL REFERENCES cases_cases(case_id) ON DELETE CASCADE,
    turn_id          TEXT        REFERENCES cases_turns(turn_id) ON DELETE SET NULL,
    user_id          TEXT        NOT NULL,
    role             TEXT        NOT NULL CHECK (role IN ('user', 'assistant')),
    kind             TEXT        NOT NULL CHECK (kind IN (
                                     'message', 'answer', 'structured_input',
                                     'report_upload', 'image_upload',
                                     'safety_urgent', 'safety_clarification',
                                     'follow_up_question', 'guidance', 'summary_ready'
                                 )),
    text             TEXT        NOT NULL,
    language         TEXT        NOT NULL DEFAULT 'en'
                                 CHECK (language IN ('en', 'ur')),
    in_reply_to      TEXT        REFERENCES cases_messages(message_id),
    ref_metadata     JSONB,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cases_messages_case_created ON cases_messages (case_id, created_at ASC);

CREATE TABLE cases_structured_inputs (
    structured_input_id TEXT     PRIMARY KEY, -- opaque ID: si_...
    case_id             TEXT     NOT NULL REFERENCES cases_cases(case_id) ON DELETE CASCADE,
    user_id             TEXT     NOT NULL,
    turn_id             TEXT     REFERENCES cases_turns(turn_id) ON DELETE SET NULL,
    input_type          TEXT     NOT NULL,
    values_json         JSONB    NOT NULL,
    rendered_text       TEXT     NOT NULL,
    origin              TEXT     NOT NULL CHECK (origin IN ('user_entered', 'report_confirmed', 'profile_fact')),
    source_report_id    TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cases_structured_inputs_case ON cases_structured_inputs (case_id, created_at ASC);
