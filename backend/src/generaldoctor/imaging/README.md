# imaging/

**Owner:** Team A  
**Phase:** A6

Image files, file-type checks, quality checks.

## HTTP routes
/cases/{id}/images

## May import
contracts/ only

## Must not import
orchestration/, models/ (use the shadow hand-off Protocol), safety/

## Rules for this module
- Quality is 'unknown' unless a reliable check exists.
- The user-facing result is always none. Images are shadow only.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/imaging/`, plus the import-boundary test `backend/tests/architecture/test_imaging_boundaries.py`.
