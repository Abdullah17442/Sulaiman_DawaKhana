# models/

**Owner:** Team B  
**Phase:** B2

Model registry, manifests, loader, plugin interface, input schemas, unit conversion, shadow runs.

## HTTP routes
/admin/models, /admin/registry/reload

## May import
contracts/ only

## Must not import
cases/, orchestration/ (models never see a case)

## Rules for this module
- SHA-256 is checked before any model file is loaded.
- Every confidence threshold is null, so every run is fallback or shadow.
- Postprocessing never exposes class labels or probabilities to users.
- The API can disable a model but cannot promote one.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/models/`, plus the import-boundary test `backend/tests/architecture/test_models_boundaries.py`.
