# context/

**Owner:** Team A  
**Phase:** A3

Per-user facts, preferences and case summaries, plus per-agent saved state.

## HTTP routes
/me, /me/context, /cases/{id}/agents

## May import
contracts/ only

## Must not import
orchestration/ and agents (agents never write context directly), cases/

## Rules for this module
- Agents only propose facts. The user confirms.
- Saved context never lowers urgency and never feeds past symptoms into a new case.
- Agent state: optimistic lock, 64 KB cap, all-or-nothing saves.
- Every function takes user_id first. Nothing reads across users.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/context/`, plus the import-boundary test `backend/tests/architecture/test_context_boundaries.py`.
