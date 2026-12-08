# explanation/

**Owner:** Team B  
**Phase:** B5

Templates (en, ur), Gemini explanation, diagnosis and medication filters, guidance block.

## HTTP routes
none

## May import
contracts/, google-genai (this module and model_check/ only)

## Must not import
cases/, safety/ internals

## Rules for this module
- The template path must work with no network.
- Gemini runs only after BEFORE_LLM and with consent. Errors fall back to the template.
- When a filter is unsure, use the template.

## Layout
Structure only for now. Each file's docstring says its purpose and the sub-phase that fills it.
Public entry point for other modules: `api.py`. Others call only that file, never the internals.

## Tests
`backend/tests/explanation/`, plus the import-boundary test `backend/tests/architecture/test_explanation_boundaries.py`.
