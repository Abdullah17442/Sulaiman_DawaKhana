# GeneralDoctor AI: project structure

> Companion to `prompt_team_a.md` and `prompt_team_b.md`.
> Based on the uploaded repository `Sulaiman_DawaKhana` and `docs/API_CONTRACT.md` v1 (draft), plan date 8 December 2026.
> **Placement:** `docs/PROJECT_STRUCTURE.md`. This path is not in `OWNERSHIP.toml` yet, so add it to the `[shared]` list in the joint Phase 0 PR (open issue O8), otherwise the ownership guard rejects it.
> **Legend:** `[A]` Team A, `[B]` Team B, `[S]` shared (frozen after Phase 0, SCR only), `[B*]` Team B as custodian (frozen, SCR only).
> **State today:** everything marked *(stub)* holds only a docstring. Only `safety/`, `model_check/` and `tests/emergency/` contain working code.

## 1. One-paragraph overview

One deployable Python package (a **modular monolith**): one process, one database, 12 modules with hard boundaries. Modules call each other only through **Protocols in `contracts/`**, never through each other's internals. A user message flows from an HTTP route (Team A) to `TurnService` (Team B), which runs the **Safety Gate** over every input of the case. Only if the gate says `no_match` may anything downstream (follow-up question, models, search, Gemini) run, and each such step runs through the gate again.

## 2. Repository tree

```
Sulaiman_DawaKhana/
├── OWNERSHIP.toml [S]            path prefix -> team_a | team_b | shared (longest prefix wins)
├── README.md [S]
├── MODEL_CONTEXT.md [S]          core contracts that must not break
├── Agent.md, laws.md [S]         TDD, CI/CD, security rules (ENG-x.x)
├── roles.md, Signals.md [S]      the 11 AI roles and 5 signal types
├── .gitattributes, .gitignore [S]
├── .github/
│   ├── CODEOWNERS [S]
│   └── workflows/
│       ├── backend-tests.yml [S] existing CI: full suite, then gold set (unchanged)
│       ├── team-a.yml [A]        ownership guard + team tests + full suite + gold set (stub)
│       └── team-b.yml [B]        same, for Team B (stub)
├── scripts/
│   └── check_ownership.py [S]    CI ownership guard (stub, Phase 0.1)
├── docs/
│   ├── API_CONTRACT.md [S]       v1 draft (source of truth for endpoints and §9 types)
│   ├── EMERGENCY_REQUIREMENTS.md [S]   ER-01..ER-15
│   ├── CLINICAL_REVIEW.md [S]    items awaiting clinician sign-off
│   ├── architecture.md, agent_design.md, model_registry.md,
│   │   safety_rules.md, data_governance.md, deployment.md [S]
│   ├── STRUCTURE_NOTES.md [S]
│   ├── PROJECT_STRUCTURE.md      this file (needs an OWNERSHIP.toml entry, O8)
│   ├── team-a/ [A]   README.md, prompt.md, clinical-review-items.md, adr/
│   └── team-b/ [B]   README.md, prompt.md, clinical-review-items.md, adr/
├── models/ [B]                   top-level model artefacts (NOT the Python package)
│   ├── model.md                  catalogue of the 10 trained models
│   ├── registry/                 model_registry.yaml, model_versions.yaml, model_approvals.yaml
│   ├── schemas/manifest.schema.json
│   ├── <pathway>_text/, <pathway>_images/   legacy folders holding the trained models
│   └── <pathway>/<model_name>/   plugin folders: manifest.json, config.yaml, preprocessing.py,
│                                 inference.py, postprocessing.py, requirements.txt, README.md,
│                                 tests/, metadata/{training_data,evaluation_metrics,model_card}.json
└── backend/
    ├── pyproject.toml [S]        Phase 0.2 adds dynamic extras from requirements/*.txt
    ├── alembic.ini [S]
    ├── requirements/
    │   ├── dev.txt [S]   llm.txt [S]   team-a.txt [A]   team-b.txt [B]
    ├── migrations/
    │   ├── env.py [S]            one version location per module
    │   ├── platform/ cases/ context/ reports/ imaging/ audit/ [A]
    │   └── orchestration/ models/ knowledge/ explanation/ summary/ [B]
    ├── src/generaldoctor/        (section 3)
    └── tests/                    (section 5)
```

## 3. The Python package: `backend/src/generaldoctor/`

| Module | Team | Purpose | HTTP routes | State |
|---|---|---|---|---|
| `contracts/` | **S** | All in-process types (contract §9), Protocols, error types, ID generator | none | stub (Phase 0.5, 0.6) |
| `safety/` | **B\*** | Emergency engine and Safety Gate. Stdlib only, zero runtime deps | none | **working** |
| `model_check/` | **B\*** | `GeminiSecondOpinion` (ER-15), optional `google-genai` | none | **working** |
| `platform/` | A | App factory, auth, errors, request ID, idempotency, rate limit, health, emergency contacts, feature flags | `/sessions`, `/health`, `/emergency-contacts` | stub |
| `cases/` | A | Cases, messages, chat history, consent, ownership, structured inputs, units, deletion | `/cases`, `/cases/{id}/messages`, `/cases/{id}/structured-inputs` | stub |
| `context/` | A | Agent state (locking, schema check), user facts, case summaries, `/me` | `/me`, `/me/context`, `/cases/{id}/agents` | stub |
| `reports/` | A | Upload, magic-byte checks, PDF text, OCR, field parser, confirmation, gate hooks | `/cases/{id}/reports` | stub |
| `imaging/` | A | Upload, magic bytes, quality check, shadow hand-off | `/cases/{id}/images` | stub |
| `audit/` | A | Workflow log, access log for audit reads, tombstones | `/admin/audit` | stub |
| `orchestration/` | B | `turn_service`, `gate_runner`, status mapping, second-opinion wiring, intake follow-up, agent registry, workflows, 11 agents | `/cases/{id}/assessments` | stub |
| `models/` | B | Registry, manifest, loader, plugin interface, input-type schemas, unit conversion, shadow runs, admin | `/admin/models`, `/admin/registry/reload` | stub |
| `knowledge/` | B | Approved sources, ingestion, index, retrieval, citations | none | stub |
| `explanation/` | B | EN/UR templates, Gemini explainer, filters (diagnosis, medication, unsafe language), guidance block | none | stub |
| `summary/` | B | Doctor summary builder (JSON) and PDF (Urdu shaping) | `/cases/{id}/summary`, `/summary.pdf` | stub |

Every module has the same skeleton: `__init__.py`, **`api.py`** (the one facade others may call), `routes.py` (HTTP), `models.py`, `schemas.py`, `repository.py` (own tables only), and a `README.md` stating *owner, phase, may import, must not import*.

### 3.1 Detail of the modules with sub-packages

```
contracts/                        [S]
  agents.py  facts.py  guidance.py  ids.py  model_runs.py  next_action.py
  safety_block.py  turn.py  errors.py
  protocols/  turn_service.py  case_store.py  context_store.py  model_registry.py
              health.py  reports_facade.py  imaging_facade.py  audit_facade.py
              (+ contacts provider, proposed in O2)

safety/                           [B*] frozen
  gate.py                         SafetyGate, Checkpoint, CaseSafetyContext, GateDecision
  emergency/
    config/emergency_rules.json   versioned DRAFT rules, lexicons, messages
    config/emergency_contacts.json  verified-only local numbers by country
    text.py phrases.py quantities.py rules.py matcher.py messages.py
    engine.py (fail-closed wrapper)  audit.py (hash-chained JSONL)  contacts.py
    validation.py (gold-set runner)  models.py (dataclasses/enums)

platform/                         [A]
  app.py  routes.py  api.py  errors.py  config.py  persistence.py
  health.py  emergency_contacts.py  feature_flags.py  validation.py
  auth/        tokens.py  sessions.py  roles.py  dependencies.py
  middleware/  request_id.py  idempotency.py  rate_limit.py
  config/      environments.yaml  feature_flags.yaml   (rename suggested, O7)

context/                          [A]
  agent_state/  store.py  locking.py  schema_check.py
  facts/        store.py  into_new_case.py  kinds.yaml  (closed list, D9)
  me.py  summaries.py  agent_routes.py

reports/                          [A]
  upload.py  storage.py  confirmation.py  gate_hooks.py
  extraction/   pdf_text.py  ocr.py  field_parser.py  status.py
  config/field_dictionary.draft.yaml      (draft, unused for guidance until approved)

orchestration/                    [B]
  turn_service.py  gate_runner.py  status_mapping.py  second_opinion.py
  intake_followup.py  followup/question_set.yaml
  agent_requests.py  saving.py
  registry/     agents.yaml  agent_versions.yaml  loader.py
  workflows/    assessment.py  background_jobs.py  steps.py
                symptom_workflow.py  lab_report_workflow.py  imaging_workflow.py
  agents/       base/  + one folder per agent, each with agent.py, state.schema.json, README.md:
                intake, safety, report_extraction, lab_interpretation, vision_quality,
                imaging_finding, multimodal_fusion, navigation (+ mapping.yaml),
                explanation, summary, audit

models/                           [B]
  base/         manifest.py  loader.py  registry.py  model_interface.py
  input_types/  cbc_lab_values, diabetes_risk_factors, lung_risk_factors, malaria_intake,
                pneumonia_hospital_panel, blood_smear_image ... (.schema.json)
  run.py  shadow.py  unit_conversion.py  admin.py

explanation/                      [B]
  templates/    en.yaml  ur.yaml
  filters/      diagnosis_filter.py  medication_filter.py  unsafe_language_filter.py  lexicons/
  gemini_explainer.py  template_engine.py  guidance_block.py

knowledge/                        [B]
  sources.py  ingestion.py  index.py  retrieval.py  citations.py  approved_sources/
summary/                          [B]
  builder.py  pdf.py  fonts/
```

## 4. Module dependency rules (enforced by import tests)

```
platform ───► orchestration ───► (Protocols in contracts/) ───► cases, context, reports, imaging, audit
                  │
                  ├──► models, knowledge, explanation, summary      (Team B internal)
                  └──► safety      (every guidance step runs through SafetyGate)

cases, reports, imaging ──► TurnService (Protocol in contracts/)   not orchestration directly (ADR-1)
context        imports nothing from orchestration or agents
models         imports nothing from cases or orchestration (models never see a case)
model_check    imports safety types only
safety         imports nothing outside safety/ (and has zero runtime dependencies)
explanation    the only module besides model_check that may import google-genai
```

Hard rules:

- **Only `orchestration/` calls the gate, a disease model, RAG or Gemini** to produce user guidance.
- **Cross-team imports are limited to `contracts/`.** Team A never imports `orchestration`, `models`, `knowledge`, `explanation`, `summary`, `safety`. Team B never imports `platform`, `cases`, `context`, `reports`, `imaging`, `audit`.
- **No cross-module foreign keys** and no reading another module's tables. Tables are prefixed (`cases_`, `ctx_`, `mdl_`...); modules refer to each other by ID.
- `platform/app.py` is the **composition root**: it builds the app, includes every router and injects the real Protocol implementations.

## 5. Tests: `backend/tests/`

| Folder | Owner | Content |
|---|---|---|
| `emergency/` (+ `gold/gss_v0.jsonl`) | **S** | Existing safety tests and gold set. Additions by SCR only |
| `contracts/` | **S** | Contract tests for `contracts/` types |
| `architecture/helpers.py`, `test_contracts_boundaries.py` | **S** | Import-boundary helper and the contracts rule |
| `architecture/test_<module>_boundaries.py` | module owner | One import-boundary test per module (contract §1.2) |
| `platform/ cases/ context/ reports/ imaging/ audit/` | A | Module tests, each with its own `conftest.py` |
| `orchestration/ models/ models_plugins/ knowledge/ explanation/ summary/` | B | Module tests, each with its own `conftest.py` |
| `test_gemini_second_opinion.py` | B (custodian) | Tests `model_check/` |
| `conftest.py` | **S** | Root fixtures only; module fixtures stay in `tests/<module>/conftest.py` |

Rules: tests use **fakes** (never real network clients); the provider of a Protocol ships a contract test that both its fake and its real implementation pass; tests needing the **real engine** are integration tests composed via the app factory (O6).

## 6. How a request flows (example: `POST /api/v1/cases/{caseId}/messages`)

```
Client
  │  Bearer token, Idempotency-Key
  ▼
platform/  request_id -> auth (current_user) -> rate limit -> idempotency        [A]
  ▼
cases/routes.py  validate text (1..4000 chars) -> get_owned_case (404 if not yours)  [A]
  │  store input (append-only history)
  ▼
TurnService.run_turn(case, FIRST_MESSAGE | NEW_ANSWER)        <- Protocol in contracts/
  ▼
orchestration/turn_service.py  -> gate_runner -> SafetyGate.check over ALL case inputs  [B]
  │      engine fails          -> engine_unavailable + generic urgent message (never no_match)
  │      matched / needs_clarification -> block, urgent or clarification message
  │      no_match              -> allow follow-up question and context proposals
  ▼
safety block + nextAction + followUp + contextProposals     (always HTTP 200)
  ▼
cases/  store assistant message (exact text shown) in history; urgent text stored even if audit fails  [A]
  ▼
Client shows safety.message FIRST, then anything else
```

For `POST /cases/{id}/assessments`, orchestration runs the gate synchronously at `BEFORE_DISEASE_MODEL` (blocked returns 200, otherwise 202), then runs model inference, retrieval, Gemini explanation, filters and navigation as background steps, each through `SafetyGate.run_guarded` at its own checkpoint. A late message added while it runs is seen at the next checkpoint and blocks the rest.

## 7. Safety result reference

| `EvaluationStatus` | `nextAction` | Downstream (LLM, search, models, explanations) | HTTP |
|---|---|---|---|
| `matched` | `show_urgent_message` | blocked | 200 |
| `needs_clarification` | `answer_clarification` | blocked until a later `no_match` | 200 |
| `engine_unavailable` | `show_urgent_message_and_retry` | blocked | 200 (never 503) |
| `no_match` | `continue` | allowed | 200 |

Gate checkpoints: `FIRST_MESSAGE`, `NEW_ANSWER`, `REPORT_DETAIL_EXTRACTED`, `REPORT_TEXT_EXTRACTED`, `BEFORE_MEDICAL_SEARCH`, `BEFORE_LLM`, `BEFORE_DISEASE_MODEL`, `BEFORE_FINAL_EXPLANATION`, `BEFORE_GUIDANCE`.

## 8. Model usage states (contract §6.4)

| Registry state | Behaviour | `modelRuns[].outcome` |
|---|---|---|
| none registered | agent fallback | `fallback` (`no_model_registered`) |
| `development` | not run | not listed |
| `staging` | **shadow**: stored for evaluation, never shown | `shadow` (admins only) |
| `production` + approval | run, postprocessed into an approved `risk_signal` | `used` |
| `production`, no approval | refused at load | `fallback` (`not_approved_for_production`) |
| `disabled` / `unavailable` | fallback | `fallback` |
| below threshold / error | fallback | `fallback` (`low_confidence` / `model_error`) |

**Today every user-facing run is `fallback` or `shadow`** (no approvals, every threshold `null`).

## 9. Phases and milestones at a glance

```
Phase 0 (joint)  A: 0.1 guard  0.2 packaging  0.3 skeleton  0.4 persistence
                 B: 0.5 contracts  0.6 Protocols  0.7 boundary tests  0.8 CI per team
                 A+B: 0.9 ADR-1/2/3 -> tag v0-baseline -> two repos          => I0
Team A: A1 platform -> A2 cases/chat ------------------------------------> I1
        A7.1 audit -> A3 context -> A4 structured inputs ------------------> I2
        A5 reports -> A6 images -> A2.5 deletion --------------------------> I3
Team B: B1 gate runner --------------------------------------------------> I1
        B2 models (shadow) -> B3 agents/assessments ------------------------> I2
        B4 knowledge -> B5 explanation/filters -> B6 summary ---------------> I3
```

## 10. Where does my change go? (quick lookup)

| I want to... | Do this |
|---|---|
| Add a route | Put it in your module's `routes.py`. The app already includes every router; do **not** edit `platform/app.py` unless you are Team A |
| Add a new type or Protocol shared by both teams | SCR to `contracts/` |
| Add a model | New folder in top-level `models/` + registry entry through a PR and CI (Team B). The API can disable but never promote |
| Add an agent | New folder in `orchestration/agents/` + entry in `registry/agents.yaml` (Team B) |
| Add a fact kind or key | Edit `context/facts/kinds.yaml` (Team A) **and** update the contract (needs PROD + CLIN review, D9) |
| Add a clinical rule, message, threshold | Never in code. Draft it in `docs/team-x/clinical-review-items.md` for CLIN; keep the config value `null` |
| Change `safety/` or the gold set | SCR approved by both leads; full suite and gold set must pass |
| Add a new shared doc | Add a prefix to `OWNERSHIP.toml` through the joint Phase 0 PR (or SCR later) |
| Add a dependency | Your own `requirements/team-x.txt`. Never `pyproject.toml`. Never to `safety/` |
