# knowledge/

**Owner:** Team B  
**Phase:** B4

Approved sources, RAG index, citations.

## HTTP routes
none

## May import
contracts/ only

## Must not import
cases/, safety/

## Rules for this module
- The approved source list starts empty, so retrieval returns nothing.
- Every citation points to an approved source.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/knowledge/`, plus the import-boundary test `backend/tests/architecture/test_knowledge_boundaries.py`.
