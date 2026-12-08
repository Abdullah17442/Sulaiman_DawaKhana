# reports/

**Owner:** Team A  
**Phase:** A5

Report files, text extraction and OCR, extracted and confirmed fields.

## HTTP routes
/cases/{id}/reports

## May import
contracts/ only

## Must not import
orchestration/, models/, safety/

## Rules for this module
- File type is checked by content, not extension.
- Every extracted field has a unit, confidence and source span.
- Unconfirmed values never leave this module.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/reports/`, plus the import-boundary test `backend/tests/architecture/test_reports_boundaries.py`.
