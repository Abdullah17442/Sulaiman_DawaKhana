# cases/

**Owner:** Team A  
**Phase:** A2 and A4

Cases, messages, chat history, consent, ownership, structured inputs.

## HTTP routes
/cases, /cases/{id}/messages, /cases/{id}/structured-inputs

## May import
contracts/ only (TurnService Protocol, CaseStore, errors)

## Must not import
orchestration/ (would create an import cycle, see ADR-1), safety/, models/

## Rules for this module
- Every case route uses one ownership check; another user's case returns 404.
- Chat history is append-only and stores the exact text shown.
- The urgent message is stored even if the audit write fails.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/cases/`, plus the import-boundary test `backend/tests/architecture/test_cases_boundaries.py`.
