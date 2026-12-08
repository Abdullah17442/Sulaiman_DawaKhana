# GeneralDoctor AI (Sulaiman DawaKhana)

Medical guidance, **not diagnosis**. The backend never diagnoses, prescribes or advises medication changes.
Every clinical value is a draft until a clinician approves it.

## Repository layout

One modular monolith under `backend/src/generaldoctor/`. Two teams work in separate repositories created
from the same `v0-baseline` tag. Each team edits only the folders it owns. `OWNERSHIP.toml` is the source of truth
and `scripts/check_ownership.py` enforces it in CI.

| Folder | Owner | What it does |
|---|---|---|
| `platform/` | Team A | HTTP app, sessions, roles, errors, health, emergency contacts |
| `cases/` | Team A | Cases, messages, chat history, consent, structured inputs |
| `context/` | Team A | User facts, case summaries, per-agent saved state |
| `reports/` | Team A | Report uploads, OCR, extracted fields |
| `imaging/` | Team A | Image uploads, quality checks |
| `audit/` | Team A | Audit log and tombstones |
| `orchestration/` | Team B | The only gate caller; agents, workflows, assessments |
| `models/` (package) and top-level `models/` | Team B | Model registry and plugins; trained model folders |
| `knowledge/` | Team B | Approved sources, RAG, citations |
| `explanation/` | Team B | Templates, Gemini explanation, response filters |
| `summary/` | Team B | Doctor summary (JSON, PDF) |
| `safety/`, `model_check/` | Team B (custodian) | Existing engine and gate. Frozen: change by SCR only |
| `contracts/` | Shared | Types and interfaces both teams build against |

Each module folder has its own `README.md` (owner, routes, what it may import).

## Rules in short
- A safety result is never an HTTP error. `engine_unavailable` is never `no_match`.
- Only `orchestration/` calls the Safety Gate.
- `safety/` imports nothing outside itself and has no runtime dependencies.
- Strict TDD: failing test first, one behaviour per commit, never weaken or skip a test or a CI stage.
- Shared files change only by a Shared Change Request approved by both team leads.

## Run the tests
```
cd backend && python -m pytest -q
cd backend/src && python -m generaldoctor.safety.emergency.validation ../tests/emergency/gold/gss_v0.jsonl
```

## Docs
`docs/API_CONTRACT.md` (v1 draft), `docs/EMERGENCY_REQUIREMENTS.md`, `docs/CLINICAL_REVIEW.md`,
`docs/team-a/`, `docs/team-b/`, `MODEL_CONTEXT.md`.
