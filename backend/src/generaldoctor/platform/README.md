# platform/

**Owner:** Team A  
**Phase:** A1 (ready for I1)

HTTP app, sessions and login, roles, errors, request IDs, repeat-request protection, rate limits, health, emergency contacts.

## HTTP routes
/sessions, /health, /emergency-contacts

## May import
contracts/, orchestration/ (only in app.py, to inject the TurnService implementation)

## Must not import
safety/ internals, models/, knowledge/, explanation/

## Rules for this module
- A safety result is never an HTTP error: matched, needs_clarification and engine_unavailable return 200.
- If a middleware fails it must not hide an urgent message already computed.
- Secrets come from environment variables only.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/platform/`, plus the import-boundary test `backend/tests/architecture/test_platform_boundaries.py`.
