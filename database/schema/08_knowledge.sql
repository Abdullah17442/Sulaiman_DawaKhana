-- =============================================================================
-- Module: knowledge (kb_ prefix)
-- Owner:  knowledge/
-- Purpose: Clinically approved medical guidance sources and RAG chunks.
-- =============================================================================

CREATE TABLE kb_sources (
    source_id       TEXT        PRIMARY KEY, -- opaque ID: kb_...
    title           TEXT        NOT NULL,
    disease_pathway TEXT,
    language        TEXT        NOT NULL DEFAULT 'en'
                                CHECK (language IN ('en', 'ur')),
    index_version   TEXT        NOT NULL,
    approved_by     TEXT,
    approved_at     TIMESTAMPTZ,
    content_sha256  TEXT        NOT NULL,
    metadata_json   JSONB       NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_kb_sources_pathway_lang ON kb_sources (disease_pathway, language);

CREATE TABLE kb_chunks (
    chunk_id      TEXT        PRIMARY KEY,
    source_id     TEXT        NOT NULL REFERENCES kb_sources(source_id) ON DELETE CASCADE,
    section_title TEXT        NOT NULL,
    chunk_index   INTEGER     NOT NULL CHECK (chunk_index >= 0),
    chunk_text    TEXT        NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, chunk_index)
);
