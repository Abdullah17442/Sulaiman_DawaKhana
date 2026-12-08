# orchestration/

**Owner:** Team B  
**Phase:** B1, B3

The only caller of the Safety Gate. Agent registry, agents, workflows, assessments, intake follow-up, navigation.

## HTTP routes
/cases/{id}/assessments

## May import
contracts/, safety/, and the other modules through their facades (api.py) or Protocols

## Must not import
reaching into another module's tables or internals

## Rules for this module
- Only this module calls SafetyGate.check or run_guarded.
- engine_unavailable is never no_match. A crash returns the generic urgent message.
- The gate re-checks all case inputs at every checkpoint.
- State and proposals are saved only for steps the user saw.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/orchestration/`, plus the import-boundary test `backend/tests/architecture/test_orchestration_boundaries.py`.
