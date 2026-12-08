# audit/

**Owner:** Team A  
**Phase:** A7

Workflow audit log, record of audit reads, deletion tombstones.

## HTTP routes
/admin/audit

## May import
contracts/ only

## Must not import
orchestration/, cases/

## Rules for this module
- An audit write failure is logged and never blocks a response.
- Every read of audit data is itself audited.
- Deletion keeps the audit chain verifiable (tombstones; may need an SCR to safety/audit.py).

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/audit/`, plus the import-boundary test `backend/tests/architecture/test_audit_boundaries.py`.
