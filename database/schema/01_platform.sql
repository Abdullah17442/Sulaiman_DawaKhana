-- =============================================================================
-- Module: platform (plat_ prefix)
-- Owner:  platform/
-- Purpose: Anonymous/registered users, auth sessions, idempotency keys.
-- =============================================================================

CREATE TABLE plat_users (
    user_id            TEXT        PRIMARY KEY, -- opaque ID: usr_...
    account_type       TEXT        NOT NULL DEFAULT 'anonymous'
                                   CHECK (account_type IN ('anonymous', 'registered')),
    role               TEXT        NOT NULL DEFAULT 'patient'
                                   CHECK (role IN ('patient', 'model_admin', 'auditor', 'clinical_reviewer')),
    preferred_language TEXT        NOT NULL DEFAULT 'en'
                                   CHECK (preferred_language IN ('en', 'ur')),
    preferred_country  CHAR(2),                 -- ISO 3166-1 alpha-2 or NULL
    remember_context   BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at         TIMESTAMPTZ
);

CREATE TABLE plat_sessions (
    session_id         TEXT        PRIMARY KEY,
    user_id            TEXT        NOT NULL REFERENCES plat_users(user_id) ON DELETE CASCADE,
    token_hash         TEXT        NOT NULL UNIQUE,
    expires_at         TIMESTAMPTZ NOT NULL,
    revoked_at         TIMESTAMPTZ,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_plat_sessions_user_id ON plat_sessions (user_id);
CREATE INDEX idx_plat_sessions_expires_at ON plat_sessions (expires_at);

CREATE TABLE plat_idempotency_keys (
    user_id            TEXT        NOT NULL REFERENCES plat_users(user_id) ON DELETE CASCADE,
    idempotency_key    UUID        NOT NULL,
    method             TEXT        NOT NULL,
    path               TEXT        NOT NULL,
    request_hash       TEXT        NOT NULL,
    response_status    INTEGER     NOT NULL,
    response_body      JSONB       NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at         TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (user_id, idempotency_key)
);

CREATE INDEX idx_plat_idempotency_expires_at ON plat_idempotency_keys (expires_at);
