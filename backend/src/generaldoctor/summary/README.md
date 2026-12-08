# summary/

**Owner:** Team B  
**Phase:** B6

Doctor-ready summary as JSON and PDF.

## HTTP routes
/cases/{id}/summary, /cases/{id}/summary.pdf

## May import
contracts/ only

## Must not import
models/, safety/ internals

## Rules for this module
- Urgent message first when an emergency matched (D3).
- Statements are quoted word for word; the PDF must render Urdu correctly.
- Contains a fixed draft notice.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/summary/`, plus the import-boundary test `backend/tests/architecture/test_summary_boundaries.py`.
