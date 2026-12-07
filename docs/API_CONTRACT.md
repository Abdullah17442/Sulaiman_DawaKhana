# GeneralDoctor AI: API contract (v1, draft)

Status: **proposed**. Waiting for ENG review and PROD sign-off. No endpoint in this document exists yet.

This contract is built on the following sources:

* the scalable agent and model architecture (plugin models, model registry, agent registry);
* [`MODEL_CONTEXT.md`](../MODEL_CONTEXT.md), which sets the core contracts that must not break;
* [`EMERGENCY_REQUIREMENTS.md`](EMERGENCY_REQUIREMENTS.md) (ER-01 to ER-15) and [`CLINICAL_REVIEW.md`](CLINICAL_REVIEW.md);
* [`models/model.md`](../models/model.md), the catalogue of the 10 trained models;
* [`laws.md`](../laws.md) and [`Agent.md`](../Agent.md) (TDD, CI/CD, security by design).

> GeneralDoctor AI gives **medical guidance, not diagnosis**. No endpoint may return a diagnosis, a
> prescription or a medication change. Every clinical value in this contract (urgency mapping, model
> thresholds, message wording) is a named config value that stays `null`/draft until a clinician (CLIN)
> supplies it.

---

## 1. Architecture: a modular monolith

The backend is **one deployable** (one Python package, one process, one database). Inside it, the code is
split into **modules with hard boundaries**. Each module:

* owns its data. No module reads another module's tables;
* exposes one in-process **facade** (`<module>/api.py`). Other modules call only the facade, never its internals;
* has its own tests, and its boundary rules are enforced by import tests, like the existing
  `tests/emergency/test_independence.py`.

Modules talk through plain function calls with the typed messages in section 9. There are no internal HTTP
calls and no message broker. A module can later move to its own service by replacing its facade with a client;
callers stay unchanged.

### 1.1 Modules

All of them live under `backend/src/generaldoctor/`.

| Module | Owns | Architecture agent(s) | HTTP routes |
|---|---|---|---|
| `safety/` (**exists**) | Emergency engine, safety gate, rules, audit chain for safety | Safety Agent | none (called only in-process) |
| `model_check/` (**exists**) | Gemini second opinion (ER-15) | (part of Safety Agent) | none |
| `cases/` | Cases, turns, inputs, **chat history** (user and assistant messages), consent, case ownership | Intake Agent | `/cases`, `/cases/{id}/messages`, `/cases/{id}/structured-inputs` |
| `context/` | **Per-user context** (confirmed profile facts, preferences, case summaries) and **per-agent saved state** for each user | (serves all agents) | `/me`, `/me/context`, `/cases/{id}/agents` |
| `reports/` | Report files, extraction, confirmed fields | Report Extraction, Lab Interpretation | `/cases/{id}/reports` |
| `imaging/` | Image files, quality checks | Vision Quality, Imaging Finding | `/cases/{id}/images` |
| `models/` | Model registry, manifests, loader, inference, shadow runs | (serves all agents) | `/admin/models` |
| `orchestration/` | Agent registry, workflows, checkpoint sequencing, assessments | Multimodal Fusion, Navigation | `/cases/{id}/assessments` |
| `knowledge/` | Approved sources, RAG index, citations | (serves Explanation) | none |
| `explanation/` | Gemini explanation, response filters (diagnosis, medication) | Explanation Agent | none |
| `summary/` | Doctor-ready summary | Summary Agent | `/cases/{id}/summary` |
| `audit/` | Workflow audit log, access log for audit reads | Audit Agent | `/admin/audit` |
| `platform/` | HTTP app, auth, errors, health, config, feature flags | none | `/sessions`, `/health`, `/emergency-contacts` |

### 1.2 Dependency rules (enforced by tests)

```
platform ──► orchestration ──► cases, context, reports, imaging, models, knowledge, explanation, summary
                    │
                    └──► safety  (every guidance step runs through SafetyGate)

context      imports nothing from orchestration or agents (agents never write context directly)

safety       imports nothing outside safety/          (existing rule, MODEL_CONTEXT §3)
model_check  imports safety types only                (it implements SecondOpinion)
models       imports nothing from cases/orchestration (models are plugins; they never see a case)
explanation  is the only module that may import google-genai, besides model_check
```

* Only `orchestration` sequences agents and calls `SafetyGate.check` / `run_guarded`.
* **No module except `orchestration` may call a disease model, RAG or Gemini to produce user guidance.**
  This keeps "every downstream step runs through the gate" true in exactly one place.
* `models/` loads plugins from the registry. Adding a model never changes code in any other module.

---

## 2. Conventions

| Item | Rule |
|---|---|
| Base path | `/api/v1`. Breaking changes need `/api/v2`. Additive fields are not breaking |
| Format | JSON, UTF-8, **camelCase** fields (this matches `EmergencyEvaluation.to_dict()`) |
| Uploads | `multipart/form-data` |
| IDs | Prefixed opaque strings: `case_…`, `turn_…`, `rpt_…`, `img_…`, `asm_…`, `sum_…`. Never sequential |
| Time | ISO 8601 UTC, for example `2026-12-07T10:15:00Z` |
| Language | `language`: `en` or `ur` (ER-06). The input text may be English, Urdu, Roman Urdu or a mix |
| Country | `country`: ISO 3166-1 alpha-2 or `null`. It is used only for emergency numbers (ER-07), never inferred |
| Idempotency | Each `POST` that adds input takes an `Idempotency-Key` header (UUID). A repeat within 24 h returns the first response |
| Request ID | Each response carries an `X-Request-Id` header. It is also written to the audit records |
| Auth | `Authorization: Bearer <token>`. See section 3 |
| Errors | `application/problem+json` (RFC 9457). See section 8 |

### 2.1 A safety outcome is never an HTTP error

`matched`, `needs_clarification` and `engine_unavailable` are **normal answers**, so they return **HTTP 200**
with the safety message in the body. A client must never need a 5xx handler to show urgent guidance.
In particular, `engine_unavailable` returns 200 with the generic urgent message. It is **never** collapsed
into `no_match`, and it is never a 503.

---

## 3. Authentication, ownership and consent (ENG-6.1)

* **Everything is owned by a user (`usr_…`).** Chat history, cases, saved user context and saved agent state
  are all keyed by `userId`, so a user sees their own history across sessions and devices.
* `POST /api/v1/sessions` creates an **anonymous user** and a session for it, and returns
  `{ "token", "userId", "expiresAt" }`. Anonymous users keep their history for as long as they keep the token.
  An account sign-in (D7) attaches that same `userId` to the account; nothing is copied or re-keyed.
* Every case belongs to the user who created it. **Every case and context route checks ownership first.**
  A case that exists but belongs to someone else returns **404**, not 403, so case IDs cannot be probed.
* Roles for `/admin/*`: `model_admin`, `auditor`, `clinical_reviewer`. Each read of audit data is itself
  audited (ER-08, AC-08.4).
* Secrets (`GEMINI_API_KEY`, token signing key) come only from environment variables or a secret manager.
* **Consent** is recorded on the case:

  | Field | Meaning | Default |
  |---|---|---|
  | `consent.dataProcessing` | The user agrees to processing for guidance. Required to create a case | none (must be `true`) |
  | `consent.externalModelProcessing` | The user's text may be sent to Gemini (second opinion, explanation) | `false` |
  | `consent.rememberContext` | Confirmed facts and case summaries may be kept **across cases** (section 5.9) | `false` |

  `dataProcessing` and `externalModelProcessing` are set per case. `rememberContext` is a **user-level**
  setting (`PATCH /api/v1/me`), because it controls data that outlives a case. Chat history inside a case is
  always kept for the life of the case: the safety gate needs every input of the case. That does not depend
  on `rememberContext`.

  `externalModelProcessing` stays switched off for everyone until PROD approves the ER-08 data policy
  (AC-15.6), whatever the user chooses. While it is off, the gate runs **rules only**, and explanations use
  approved templates instead of Gemini. The safety floor never depends on this flag.

---

## 4. Shared response blocks

### 4.1 `safety` block

Every case response that ran the gate includes it. It is a **user-safe projection** of
`EmergencyEvaluation.to_dict()`. The full dict is available only through `/admin/audit`.

```json
{
  "evaluationId": "ev_7f2c…",
  "checkpoint": "new_answer",
  "status": "needs_clarification",
  "explanationsAllowed": false,
  "message": {
    "messageId": "MSG-CLARIFY-TIMING",
    "kind": "clarification",
    "text": "Is this happening now? If you are not sure, seek urgent medical care now or contact your local emergency services.",
    "language": "en",
    "clinicalApprovalStatus": "draft",
    "isFallback": false
  },
  "messages": [ "…every resolved message, same shape…" ],
  "clarificationReasons": ["timing_unclear"],
  "mentions": [
    {
      "concept": "chest_pain",
      "matchedText": "chest pain",
      "assertion": "uncertain",
      "charStart": 8,
      "charEnd": 18,
      "inputId": "turn_01"
    }
  ],
  "emergencyContacts": null,
  "ruleSetVersion": "0.1.0-draft",
  "clinicalApprovalStatus": "draft",
  "secondOpinion": { "status": "not_asked" },
  "retryAllowed": false
}
```

| Field | Source | Notes |
|---|---|---|
| `status` | `EvaluationStatus` | `matched`, `needs_clarification`, `no_match` or `engine_unavailable` |
| `checkpoint` | `Checkpoint` | lower-case value of the gate checkpoint that produced this result |
| `explanationsAllowed` | `evaluation.explanations_allowed` | `true` only after a successful `no_match` |
| `message` | `GateDecision.user_message` | **The client shows this before anything else.** `null` only for `no_match` |
| `clarificationReasons` | `RuleOutcome.clarification_reasons` (ER-11) | `severity_unknown`, `timing_unclear`, `other_person`, `uncertain_wording`, `near_symptom` |
| `mentions` | `evaluation.mentions` (ER-11 §3) | It lets the UI explain what was understood. Negated mentions are included |
| `emergencyContacts` | contacts file (ER-07) | Only verified, unexpired entries for the case's `country`. Otherwise `null`, and the message uses the generic wording |
| `secondOpinion.status` | ER-15 | `not_asked`, `unchanged`, `escalated`, `unavailable`, or `null` when no model is configured. The model's quoted evidence is **not** returned to users |
| `retryAllowed` | `GateDecision.retry_allowed` | Meaningful only for `engine_unavailable` |

### 4.2 `nextAction`

Each case response tells the client what to do next, so client code never has to re-derive safety logic.

| `nextAction` | When | Client behaviour |
|---|---|---|
| `show_urgent_message` | `matched` | Show `safety.message` full screen. Hide all other guidance. Show `emergencyContacts` if present |
| `show_urgent_message_and_retry` | `engine_unavailable` | Same as above. Offer a retry only when `retryAllowed` is `true` |
| `answer_clarification` | `needs_clarification` | Show the question **and** its safe next step. The case stays blocked until a later evaluation returns `no_match` (ER-12) |
| `continue` | `no_match` | Further input or an assessment may proceed |

### 4.3 `guidance` block

Returned only by an assessment that passed every checkpoint. It follows the architecture's "final user
response", and section 15 of the architecture requires every field.

```json
{
  "userMessage": "Your report mentions bilateral lower-lobe opacities. A clinician should review these findings together with your symptoms. Seek urgent care if you have severe breathing difficulty, chest pain, confusion or fainting.",
  "language": "en",
  "recommendedNextStep": "same_day_clinician_review",
  "urgency": "urgent_same_day_care",
  "confidence": "medium",
  "uncertainty": "The report text was confirmed by you; no radiologist report or vital signs were provided.",
  "missingInformation": ["radiologist_report", "clinical_vitals"],
  "sources": [
    { "sourceId": "kb_pneumonia_guidance_v1", "title": "Pneumonia guidance (approved source)", "section": "When to seek care" }
  ],
  "modelRuns": [
    { "modelId": "pneumonia_xray_finding_detector", "modelVersion": "v1.0.0", "outcome": "fallback", "fallbackAction": "request_clinician_review", "reason": "not_approved_for_production" }
  ],
  "explanation": { "generatedBy": "template", "filtered": false },
  "doctorSummaryAvailable": true,
  "disclaimer": "GeneralDoctor AI does not diagnose disease or replace medical advice."
}
```

Enums. **Engineering defines the names only. CLIN owns how inputs map to them**, and that mapping stays
`null`/draft until it is approved:

* `recommendedNextStep`: `emergency_services_now`, `urgent_same_day_care`, `same_day_clinician_review`,
  `routine_clinician_visit`, `discuss_with_clinician_at_next_visit`.
* `urgency`: `emergency`, `urgent_same_day_care`, `soon`, `routine`.
* `confidence`: `low`, `medium`, `high`. When the mapping is unset, the value is `low`, never `high`.
* `explanation.generatedBy`: `gemini` or `template`. `filtered: true` means the response filters
  (diagnosis, medication, unsafe language) rejected the Gemini text and an approved template was used instead.

**What `guidance` never contains:** a disease probability, a model class label (for example "Malignant" or
"Parasitized"), a diagnosis, a medication name or dose, or a treatment plan. `modelRuns` reports only
**whether** a model contributed and why not, never its raw output (see section 6.4).

---

## 5. Public endpoints

### 5.1 Sessions and reference data

| Method and path | Purpose |
|---|---|
| `POST /api/v1/sessions` | Create an anonymous user and session. Returns `{ "token", "userId", "expiresAt" }` |
| `GET /api/v1/emergency-contacts?country=PK` | Verified, unexpired contacts for a country. Returns an empty list if none, never a guessed number (ER-07) |
| `GET /api/v1/health` | Liveness and component health (section 7) |

### 5.2 Cases

#### `POST /api/v1/cases`

Creates a case (`CaseSafetyContext`). The first message may be sent in the same call.

```json
{
  "language": "ur",
  "country": "PK",
  "consent": { "dataProcessing": true, "externalModelProcessing": false },
  "firstMessage": "seene mein dard hai aur saans nahi aa rahi"
}
```

Response `201`: `{ "caseId", "createdAt", "turn": <TurnResult or null> }`. When `firstMessage` is present,
the gate runs at `Checkpoint.FIRST_MESSAGE`.

#### `GET /api/v1/cases`

Lists **the current user's** cases, newest first, with cursor pagination (`?cursor=…&limit=20`, at most 100).
Each item: `{ "caseId", "title", "createdAt", "lastActivityAt", "latestSafetyStatus", "status" }`.
`title` is the first 60 characters of the first message; it is not generated by a model. `status` is `open` or
`closed`.

#### `GET /api/v1/cases/{caseId}`

Returns the case: settings, the latest `safety` block, reports, images, assessments and summary status. The
conversation itself is read with `GET /cases/{caseId}/messages` (section 5.3). **The latest safety block always reflects all inputs of the case**, because
the gate re-evaluates the whole case at every checkpoint.

#### `PATCH /api/v1/cases/{caseId}`

Changes only `language`, `country` or `consent.externalModelProcessing`. A change to `country` affects only
which emergency contacts are shown.

#### `POST /api/v1/cases/{caseId}/close`

Marks the case `closed`. A closed case keeps its chat history and can be read, but new input returns `409`
(`case_closed`); the user starts a new case. If `rememberContext` is on, a case summary is saved (section 5.9).

#### `DELETE /api/v1/cases/{caseId}`

Deletion request (ER-08). Returns `202`. Case content is removed under the retention policy, and the audit
chain gets tombstone records so `verify_chain()` still passes.

### 5.3 Messages: `POST /api/v1/cases/{caseId}/messages`

This adds a `SafetyInput` and runs the gate. It is the main conversational endpoint.

```json
{
  "text": "I have chest pain since this morning",
  "kind": "message",
  "inReplyTo": null
}
```

| Field | Rule |
|---|---|
| `text` | 1 to 4,000 characters, after trimming. Control characters other than newline are rejected (`422`) |
| `kind` | `message` → `InputSource.USER_MESSAGE`; `answer` → `InputSource.USER_ANSWER` |
| `inReplyTo` | Optional `messageId` of the clarification being answered |

Checkpoint: `FIRST_MESSAGE` for the case's first input, otherwise `NEW_ANSWER`.

Response `200`, a **TurnResult**:

```json
{
  "caseId": "case_9QxT…",
  "turnId": "turn_02",
  "safety": { "…section 4.1…" },
  "nextAction": "answer_clarification",
  "followUp": null,
  "assistantMessages": [ { "messageId": "msg_002", "role": "assistant", "kind": "safety_clarification", "…": "…" } ],
  "contextProposals": []
}
```

`assistantMessages` holds the chat-history entries this turn added (same shape as
`GET /cases/{caseId}/messages`), so the client can append them without re-reading history.
`contextProposals` is described in section 5.9.

* `followUp` holds the **Intake Agent's** next structured question (for example "How long have you had the
  cough?"). It is present **only** when `safety.status` is `no_match`, because generating it is downstream work.
  When Gemini is not allowed, the question comes from the structured question set (agent fallback
  `ask_structured_questions`).
* An unanswered clarification, or an "I don't know" answer, never opens the gate (ER-12, AC-12.3).

#### `GET /api/v1/cases/{caseId}/messages` (chat history)

Returns the case's full conversation: what the user sent **and** what the system showed, in order. Cursor
pagination, oldest first by default (`?cursor=…&limit=50&order=asc|desc`, at most 200).

```json
{
  "caseId": "case_9QxT…",
  "items": [
    {
      "messageId": "msg_001", "role": "user", "kind": "message",
      "text": "I have chest pain since this morning", "language": "en",
      "createdAt": "2026-12-07T10:15:00Z", "turnId": "turn_01"
    },
    {
      "messageId": "msg_002", "role": "assistant", "kind": "safety_clarification",
      "text": "How severe is the pain? If you are not sure, seek urgent medical care now…",
      "language": "en", "createdAt": "2026-12-07T10:15:01Z", "turnId": "turn_01",
      "ref": { "evaluationId": "ev_7f2c…", "safetyMessageId": "MSG-CLARIFY-SEVERITY", "status": "needs_clarification" }
    }
  ],
  "nextCursor": null
}
```

| `role` | `kind` values | Written by |
|---|---|---|
| `user` | `message`, `answer`, `structured_input`, `report_upload`, `image_upload` | the user |
| `assistant` | `safety_urgent`, `safety_clarification`, `follow_up_question`, `guidance`, `summary_ready` | the system |

Rules:

* **History is append-only.** No endpoint edits or deletes a single message. A user correction is a new
  message. This matches the gate, where nothing retracts an earlier statement (CLINICAL_REVIEW §H), so the
  history shown is exactly what the gate evaluated.
* Assistant messages store the **exact text shown**, with the IDs that produced it (`evaluationId`,
  `safetyMessageId`, `assessmentId`). Re-reading history never regenerates text.
* An urgent message is stored even if the audit write failed (ER-09).
* `role: "system"` and prompts sent to Gemini are **never** part of chat history. They live only in the
  audit log.

### 5.4 Structured inputs: `POST /api/v1/cases/{caseId}/structured-inputs`

These are typed values such as lab results and risk factors. Tabular models need them, and users may enter
them by hand or confirm them after report extraction.

```json
{
  "inputType": "cbc_lab_values",
  "values": {
    "age_years": 29, "sex": "female",
    "platelets": { "value": 85, "unit": "10^3/uL" },
    "wbc": { "value": 3.1, "unit": "10^3/uL" },
    "hct": { "value": 44, "unit": "%" }
  },
  "origin": "user_entered"
}
```

* `inputType` must be one that the **model registry** declares (section 6.2). The body is validated against
  that input type's JSON Schema. An unknown type or an invalid body returns `422`, with the failing fields.
* **Every numeric lab value carries its unit.** The `models/` module converts it to the unit the model was
  trained on. This prevents the unit shortcut found in the dengue data (`model.md` §3.2).
* `origin`: `user_entered` or `report_confirmed`.
* The values are also rendered as text and added to the case as `InputSource.STRUCTURED_INTAKE`, so the
  emergency rules see them. The gate runs at `NEW_ANSWER` and returns a TurnResult.

### 5.5 Reports

#### `POST /api/v1/cases/{caseId}/reports`

Accepts `multipart/form-data` with `file` (PDF, PNG or JPEG, at most 10 MB) **or** `text`, plus `reportType`
(`lab`, `cbc`, `xray_report`, `ct_report`, `blood_smear_report`, `other`).

* The file type is checked by its content (magic bytes), not by its extension. The file is stored outside the
  web root under a generated name. The original filename is kept only as metadata.
* Response `202`: `{ "reportId", "status": "extracting" }`. Extraction runs in the background.

#### `GET /api/v1/cases/{caseId}/reports/{reportId}`

```json
{
  "reportId": "rpt_1a…",
  "status": "needs_confirmation",
  "reportType": "cbc",
  "extractedFields": [
    { "field": "platelets", "value": 85, "unit": "10^3/uL", "confidence": "high", "sourceSpan": "PLT 85" }
  ],
  "safety": { "…the gate ran at REPORT_TEXT_EXTRACTED, then at REPORT_DETAIL_EXTRACTED for each detail…" },
  "nextAction": "continue"
}
```

`status` values: `extracting`, `needs_confirmation`, `confirmed`, `failed`. A failed extraction is a
`service_error`, never a safety verdict. The safety block still reflects all other inputs.

#### `PUT /api/v1/cases/{caseId}/reports/{reportId}/fields`

The user confirms or corrects the extracted fields (agent fallback `ask_user_to_confirm_fields`). Confirmed
fields become a structured input with `origin: report_confirmed`. **Report-derived values are never sent to a
model until they are confirmed.**

### 5.6 Images

#### `POST /api/v1/cases/{caseId}/images`

Accepts `multipart/form-data` with `file` (PNG or JPEG, at most 15 MB) and `imageType` (`chest_xray`,
`ct_slice` or `blood_smear`).

Response `201`:

```json
{
  "imageId": "img_44…",
  "imageType": "chest_xray",
  "quality": { "status": "acceptable", "reasons": [] },
  "userFacingResult": "none"
}
```

* `quality.status`: `acceptable`, `retake_requested` or `unknown` (when no quality model is registered).
  Checking quality is the only image processing a user sees.
* `userFacingResult` is always `none` in the MVP. **The MVP PRD (v1.1 §5.2) excludes diagnosis from X-ray, CT
  or blood-smear images** (`model.md`). An image may be run by a registered model in **shadow** mode for
  evaluation (section 6.4), but its output never reaches the user. It reaches the doctor summary only as
  "an image was provided".

### 5.7 Assessments: `POST /api/v1/cases/{caseId}/assessments`

This runs the full guidance workflow (`orchestration/`) over everything in the case.

```json
{ "pathwayHint": "dengue" }
```

`pathwayHint` is optional: `diabetes`, `lung_cancer`, `dengue`, `malaria`, `covid19` or `pneumonia`. It
narrows which registered models and knowledge sources are considered. It is a hint, not a diagnosis, and it
never changes safety behaviour.

**Urgent guidance never waits for slow work:**

1. The gate runs synchronously first, at `BEFORE_DISEASE_MODEL`.
   * If it is blocked (`matched`, `needs_clarification` or `engine_unavailable`): return **`200`** with
     `{ "assessmentId", "status": "blocked", "safety", "nextAction" }`. Nothing downstream runs.
   * If it is `no_match`: return **`202`** with `{ "assessmentId", "status": "running" }`.
2. The background workflow runs each step through `SafetyGate.run_guarded`, in this order:

   | Step | Checkpoint | Agent(s) |
   |---|---|---|
   | Model inference (registry, section 6) | `BEFORE_DISEASE_MODEL` | Lab Interpretation, Imaging Finding (shadow only), Multimodal Fusion |
   | Knowledge retrieval (RAG) | `BEFORE_MEDICAL_SEARCH` | (knowledge) |
   | Gemini explanation | `BEFORE_LLM` | Explanation |
   | Response filters and final text | `BEFORE_FINAL_EXPLANATION` | Explanation, Safety |
   | Next step | `BEFORE_GUIDANCE` | Navigation |

   The architecture requires the **Safety Agent to run after model predictions and before the response
   reaches the user**. The last two checkpoints guarantee this.

#### `GET /api/v1/cases/{caseId}/assessments/{assessmentId}`

```json
{
  "assessmentId": "asm_3c…",
  "status": "completed",
  "safety": { "…result at the last checkpoint reached…" },
  "nextAction": "continue",
  "guidance": { "…section 4.3…" },
  "steps": [
    { "step": "model_inference", "checkpoint": "before_disease_model", "outcome": "ok" },
    { "step": "knowledge_retrieval", "checkpoint": "before_medical_search", "outcome": "ok" },
    { "step": "explanation", "checkpoint": "before_llm", "outcome": "service_error", "errorCode": "llm_unavailable" },
    { "step": "final_text", "checkpoint": "before_final_explanation", "outcome": "ok" },
    { "step": "navigation", "checkpoint": "before_guidance", "outcome": "ok" }
  ]
}
```

| `status` | Meaning |
|---|---|
| `running` | In progress. Poll with backoff, at most once a second. |
| `blocked` | A checkpoint returned something other than `no_match`. `guidance` is `null`, and `safety.message` must be shown. |
| `completed` | Every checkpoint passed. `guidance` is present. Some steps may have a `service_error` and a fallback (for example a template instead of Gemini). |
| `failed` | A step with no fallback failed. `guidance` is `null`; the safety block is still current. |

A new input added while an assessment is `running` makes the remaining checkpoints see that input. The
gate re-evaluates all case inputs, so a late emergency still blocks the assessment.

### 5.8 Doctor summary

| Method and path | Purpose |
|---|---|
| `POST /api/v1/cases/{caseId}/summary` | Build the summary (Summary Agent). Returns `202` with `{ "summaryId" }` |
| `GET /api/v1/cases/{caseId}/summary` | JSON summary |
| `GET /api/v1/cases/{caseId}/summary.pdf` | Downloadable PDF |

The summary lists the following:

* the user's statements, verbatim, with their language;
* every emergency evaluation and message shown, with the rule-set version;
* confirmed report fields with units, and the images provided (type and quality only);
* the guidance given and the sources cited;
* the missing information;
* a fixed notice: *"Generated by GeneralDoctor AI. Not a diagnosis. All clinical rules are drafts pending
  clinical approval"* (while that is true).

Building the summary is downstream work. If the latest safety status is `matched`, the summary is still
produced, because it helps the clinician who receives the patient, and it puts the urgent message first.

### 5.9 User context and saved agent state

Agents are **stateless code**: any process can run any agent for any user. What an agent knows about a user
is **saved data** in the `context/` module, loaded before each agent run and saved after it. There are two
levels:

| Level | Key | Lifetime | Holds | Example |
|---|---|---|---|---|
| **Agent state** | `(userId, caseId, agentName)` | the case | One agent's working memory for that conversation | Intake Agent: questions asked, answers collected, questions still open |
| **User context** | `userId` | across cases; needs `rememberContext` | Confirmed facts and preferences the user agreed to keep | age, sex, pregnancy, known long-term conditions, preferred language, summaries of past cases |

#### Safety rules for saved context

1. **Saved context never makes anything less urgent.** Context is given to agents and to the summary. It is
   **never** used to skip, shorten or override a gate check.
2. **Symptoms from past cases are never fed into a new case's emergency evaluation.** The gate evaluates
   only the inputs of the current case. Last month's "chest pain" must not read as current chest pain
   (ER-05), and it must not make the new case look safer.
3. **Only confirmed profile facts reach the gate.** When a new case is created and `rememberContext` is on,
   confirmed facts of kind `demographic` or `population` (age, pregnancy) are added to the case once, as a
   `STRUCTURED_INTAKE` input, so age-scoped rules (ER-13) can use them. They appear in chat history as
   `role: user, kind: structured_input`, so the user can see what was used.
4. **Agents can only propose facts; the user confirms them.** An agent, and Gemini in particular, never writes
   a fact into user context directly. Proposals wait as `proposed` until the user confirms or rejects them.
   A model's guess about a user's health can therefore never become a remembered fact.
5. **Nothing diagnostic is stored as a fact.** The fact kinds are a closed list (below). No kind exists for a
   disease result, a model output or a "likely condition".

#### `GET /api/v1/me` and `PATCH /api/v1/me`

```json
{
  "userId": "usr_5K…",
  "accountType": "anonymous",
  "preferences": { "language": "ur", "country": "PK" },
  "consent": { "rememberContext": true },
  "createdAt": "2026-12-01T09:00:00Z"
}
```

`PATCH` changes `preferences` and `consent.rememberContext`. New cases copy `language` and `country` from
`preferences` unless the request sets them. Turning `rememberContext` **off** stops new facts and summaries
from being saved and stops existing ones from being used. It does not delete them; `DELETE /me/context` does.

#### `GET /api/v1/me/context`

```json
{
  "userId": "usr_5K…",
  "facts": [
    {
      "factId": "fact_01", "kind": "demographic", "key": "age_years", "value": 34,
      "status": "confirmed", "source": { "caseId": "case_9QxT…", "messageId": "msg_001" },
      "confirmedAt": "2026-12-07T10:20:00Z"
    },
    {
      "factId": "fact_02", "kind": "condition_history", "key": "long_term_condition", "value": "asthma",
      "status": "proposed", "proposedBy": "intake_agent",
      "source": { "caseId": "case_9QxT…", "messageId": "msg_005" }
    }
  ],
  "caseSummaries": [
    {
      "caseId": "case_2Ab…", "closedAt": "2026-11-20T18:00:00Z",
      "text": "User asked about a fever lasting 3 days. They were advised to see a clinician the same day.",
      "generatedBy": "template"
    }
  ]
}
```

| `kind` (closed list) | Allowed `key`s |
|---|---|
| `demographic` | `age_years`, `sex` |
| `population` | `pregnant`, `breastfeeding` |
| `condition_history` | `long_term_condition` (user-stated, free text, max 100 characters) |
| `lifestyle` | `smoking_status`, `pack_years` |
| `preference` | `contact_preference`, `reading_level` |

A key outside this table returns `422`. Adding a kind is a contract change, so it needs this document updated
and a PROD + CLIN review.

| Method and path | Purpose |
|---|---|
| `POST /api/v1/me/context/facts` | The user adds a fact. It is saved as `confirmed` |
| `POST /api/v1/me/context/facts/{factId}/confirm` | Confirm a `proposed` fact. The user may correct `value` in the body |
| `POST /api/v1/me/context/facts/{factId}/reject` | Reject a proposal. The same proposal is not offered again |
| `DELETE /api/v1/me/context/facts/{factId}` | Forget one fact |
| `DELETE /api/v1/me/context/case-summaries/{caseId}` | Forget one past-case summary |
| `DELETE /api/v1/me/context` | Forget all user context. Chat history is kept until its case is deleted |
| `DELETE /api/v1/me` | Delete the user and everything they own (ER-08). Returns `202`. Audit chain tombstones are used |

Pending proposals are also returned on each TurnResult as `contextProposals: [ { "factId", "key", "value" } ]`,
so the client can ask "Should we remember that you have asthma?" in the conversation itself. A proposal is
only shown when `safety.status` is `no_match`; urgent screens never show it.

**Case summaries** are written when a case is closed (`POST /api/v1/cases/{caseId}/close`) and
`rememberContext` is on. They are built from the **template** text of the guidance given, not by Gemini, so a
summary never adds anything that was not shown to the user. They contain no model output.

#### `GET /api/v1/cases/{caseId}/agents` and `GET /api/v1/cases/{caseId}/agents/{agentName}/state`

These show the saved per-agent state for the user's own case, for transparency and support. They are
read-only: only `orchestration` writes agent state.

```json
{
  "caseId": "case_9QxT…",
  "agentName": "intake_agent",
  "agentVersion": "1.0.0",
  "stateVersion": 7,
  "updatedAt": "2026-12-07T10:22:00Z",
  "state": {
    "askedQuestions": ["symptom_duration", "fever_measured"],
    "collected": { "symptom_duration": "3 days", "fever_measured": "yes" },
    "openQuestions": ["temperature_value"]
  }
}
```

* Each agent declares a JSON Schema for its `state` in the agent registry (`state_schema`, section 9.4). State
  that fails the schema is not saved, and the agent starts from empty state on its next run. It is never
  partly saved.
* `stateVersion` increases on each save. A save with an old `stateVersion` is rejected and retried
  (optimistic locking), so two concurrent turns cannot overwrite each other.
* Agent state is capped at 64 KB per agent per case.
* A new `agentVersion` with an incompatible schema starts from empty state. Agents must cope with empty
  state, because that is also the state of every new case.

---

## 6. Model registry and plugin contract

### 6.1 Rule: a new model is a new folder plus a registry entry

```
models/<pathway>/<model_name>/
  manifest.json      model.(joblib|pt|onnx)    config.yaml      preprocessing.py
  postprocessing.py  inference.py              requirements.txt README.md
  tests/             metadata/{training_data,evaluation_metrics,model_card}.json
```

The registry (`models/registry/model_registry.yaml`) is **read at start-up and on reload**. Promotion,
rollback and new versions change that file **only through a pull request and the CI pipeline** (ENG-5.2).
The API can read the registry and can disable a model (section 6.5). It cannot promote one.

### 6.2 Manifest (`manifest.json`)

This is the architecture's manifest, with the fields our models need.

```json
{
  "modelId": "dengue_cbc_ns1_model",
  "modelName": "Dengue NS1 result from blood count",
  "modelVersion": "v1.0.0",
  "modelType": "tabular_classification",
  "diseasePathway": "dengue",
  "inputType": "cbc_lab_values",
  "inputSchema": "schemas/cbc_lab_values.v1.json",
  "outputType": "risk_signal",
  "status": "development",
  "artifact": {
    "file": "models/dengue/cbc_ns1_model/model.joblib",
    "format": "joblib",
    "sha256": "<recorded at registration>"
  },
  "featureMap": {
    "Age (year)": "age_years", "Sex": "sex", "PLT": "platelets", "WBC": "wbc",
    "HCT": "hct", "RBC": "rbc", "Lymph %": "lymphocytes_pct", "Neut %": "neutrophils_pct"
  },
  "trainingUnits": { "platelets": "10^3/uL", "wbc": "10^3/uL" },
  "confidenceThreshold": null,
  "fallbackAction": "request_clinician_review",
  "safetyRequired": true,
  "approvedForProduction": false,
  "approval": { "status": "pending_review", "approvedBy": null, "approvedAt": null },
  "owner": "AI Research Team",
  "trainingDataVersion": "DEN_004_clean",
  "evaluationMetrics": { "evaluation": "5-fold CV", "accuracy": 0.945, "recall": 0.975, "rocAuc": 0.986 },
  "knownLimitations": ["Predicts an NS1 antigen result; does not replace the test", "Unit mismatch in 40 training rows"]
}
```

The loader enforces these rules:

* **`sha256` is required.** If the file's hash does not match, the model is not loaded, and its status becomes
  `unavailable`. `.joblib` and `.pt` files are pickles that execute code when loaded (`model.md` §5.5), so
  ONNX or safetensors is preferred for production.
* **`confidenceThreshold: null` means no clinical threshold has been approved.** Such a model may run only in
  shadow mode (section 6.4).
* `featureMap` maps the training column names (left) to API field names (right). API fields are always
  `snake_case` and carry units, and the training names stay inside the plugin.
* `approvedForProduction: true` requires `approval.approvedBy` and `approval.approvedAt`. Otherwise the
  registry refuses to load, just as the safety rules loader refuses an approval with no approver.

### 6.3 Registered input types (from the trained models)

| `inputType` | Fields (API names) | Used by |
|---|---|---|
| `diabetes_risk_factors` | `sex`, `age_years`, `hypertension`, `heart_disease`, `smoking_history`, `bmi`, `hba1c_pct`, `blood_glucose_mg_dl` | `diabetes_text` |
| `cbc_lab_values` | `age_years`, `sex`, `platelets`, `wbc`, `hct`, `rbc`, `lymphocytes_pct`, `neutrophils_pct` (each value with its unit) | `dengue_text` |
| `lung_risk_factors` | `age_years`, `sex`, `smoker`, `smoking_years`, `cigarettes_per_day`, `pack_years`, `passive_smoking`, `occupational_exposure`, `family_history_cancer`, `copd`, `asthma`, `previous_tb`, `chronic_cough`, `chest_pain`, `shortness_of_breath`, `fatigue` | `lung_cancer_text` |
| `malaria_intake` | `pregnant`, `rainfall_season`, `symptoms_text` | `malaria_text` (see note) |
| `pneumonia_hospital_panel` | 53 fields: vitals, blood chemistry, blood count and derived indices | `pneumonia_text` (see note) |
| `covid_cbc_values` | **TBD.** The feature list is in `bundle["features"]`, and the dataset is not in the repo | `covid19_text` |
| `chest_xray_image`, `ct_slice_image`, `blood_smear_image` | an image ID (section 5.6) | the image models, shadow only |

Notes from `model.md` that the contract must respect:

* **`malaria_text`** depends on `lab_infection_rate` and on the clinician's free-text working diagnosis. These
  are not user-available, and they are close to the target. Its input type is listed, but the model stays
  `development` until it is retrained without them.
* **`pneumonia_text`** needs hospital measurements (ferritin, procalcitonin, D-dimer and others) that an app
  user normally does not have. The input type accepts partial data, but the model runs only when the
  registry's `minimumFields` are present. Otherwise its outcome is `skipped: insufficient_input`.
* **`chest_pain` and `shortness_of_breath`** in `lung_risk_factors` are also emergency signs. The structured
  input endpoint feeds them to the emergency engine (section 5.4) **before** any model sees them.

### 6.4 How a model is used (`modelRuns`)

| Registry state | What happens | `modelRuns[].outcome` |
|---|---|---|
| no model registered for the input | agent fallback | `fallback` (`reason: no_model_registered`) |
| `development` | not run | not listed |
| `staging` | run in **shadow**: the output is stored for evaluation only, never shown or used for guidance | `shadow` (shown only to admins) |
| `production` with a recorded approval | run. Postprocessing turns the output into an approved `risk_signal` that Navigation may use | `used` |
| `production` without an approval | refused at load | `fallback` (`reason: not_approved_for_production`) |
| `disabled` or `unavailable` | agent fallback | `fallback` (`reason: model_disabled` or `model_unavailable`) |
| below `confidenceThreshold` | agent fallback | `fallback` (`reason: low_confidence`) |
| inference error or timeout | `service_error`, then the fallback | `fallback` (`reason: model_error`) |

**Current state:** no model in `models/` has an approval, and every `confidenceThreshold` is `null`. So **every
user-facing run today is `fallback` or `shadow`**, and guidance comes from the rules, the knowledge base and
templates only. This is intended. It lets the full API be built and tested now.

### 6.5 Admin: model registry (roles `model_admin`, `clinical_reviewer`)

| Method and path | Purpose |
|---|---|
| `GET /api/v1/admin/models` | List the registry entries with their current version, status and approval |
| `GET /api/v1/admin/models/{modelId}` | Show all versions, the manifest, metrics and hash check |
| `POST /api/v1/admin/models/{modelId}/disable` | **Kill switch.** Body: `{ "reason" }`. Takes effect at once. The agent uses its fallback. Audited |
| `GET /api/v1/admin/models/{modelId}/shadow-results` | Shadow outputs for evaluation, de-identified |
| `POST /api/v1/admin/models/{modelId}/evaluate` | Run the model's test suite and gold cases in staging. Returns `202` and a report ID |
| `POST /api/v1/admin/registry/reload` | Reload the registry after a CI deploy |

Disabling can only make the system **safer** (fallback to clinician review). It works like ER-15, where
the model can only escalate. Enabling, promoting and rolling back go through a registry PR and CI, so there
is a review trail and no manual deploy (ENG-5.2).

---

## 7. Health: `GET /api/v1/health`

```json
{
  "status": "degraded",
  "components": {
    "emergencyEngine": { "status": "ok", "ruleSetVersion": "0.1.0-draft", "selfTest": "passed" },
    "audit": { "status": "degraded", "failedWrites": 3, "outboxPending": 3 },
    "secondOpinion": { "status": "disabled" },
    "modelRegistry": { "status": "ok", "loaded": 0, "shadow": 2, "disabled": 0, "unavailable": 1 },
    "knowledge": { "status": "ok", "indexVersion": "kb_2026_12_01" }
  }
}
```

* `audit: degraded` while audit writes fail (AC-09.4). Urgent guidance is still returned (ER-09).
* If `emergencyEngine` is anything other than `ok`, the overall status is `unavailable`. Case endpoints still
  answer, with `engine_unavailable` and the generic urgent message.

---

## 8. Errors

Errors use `application/problem+json`:

```json
{
  "type": "https://generaldoctor.ai/errors/validation",
  "title": "Invalid input",
  "status": 422,
  "code": "invalid_structured_input",
  "detail": "platelets.unit is required",
  "requestId": "req_8d…",
  "errors": [{ "field": "values.platelets.unit", "message": "required" }]
}
```

| HTTP | `code` | When |
|---|---|---|
| 400 | `malformed_request` | The JSON cannot be parsed |
| 401 | `unauthenticated` | The token is missing, invalid or expired |
| 403 | `forbidden` | Only for admin routes, when the role is missing |
| 404 | `not_found` | The resource does not exist **or is not yours** |
| 409 | `idempotency_conflict` | The same `Idempotency-Key` was sent with a different body |
| 409 | `case_closed` | New input sent to a closed case |
| 409 | `fact_not_proposed` | Confirming or rejecting a fact that is not `proposed` |
| 413 | `payload_too_large` | The upload is over its limit |
| 415 | `unsupported_media_type` | The file content is not an accepted type |
| 422 | `invalid_input`, `invalid_structured_input`, `unknown_input_type`, `consent_required` | Boundary validation failed |
| 429 | `rate_limited` | Too many requests. A `Retry-After` header is included |
| 500 | `internal_error` | An unexpected failure **outside** the safety path |

**No safety status ever appears as an HTTP error** (section 2.1). If the gate itself crashes, the response is
HTTP 200 with `engine_unavailable` (failure reason `engine_crashed`) and the generic urgent message.

---

## 9. Internal contracts (in-process, between modules)

These are the architecture's agent and model messages, as frozen dataclasses (`str` Enums,
`from __future__ import annotations`), following the existing style in `safety/emergency/models.py`.
They are shown as JSON for readability.

### 9.1 Agent request (orchestration to agent)

```json
{
  "requestId": "asm_3c…:model_inference",
  "caseId": "case_9QxT…",
  "agent": "lab_interpretation_agent",
  "checkpoint": "before_disease_model",
  "inputs": [{ "inputId": "si_02", "inputType": "cbc_lab_values", "values": { "…" : "…" } }],
  "pathwayHint": "dengue",
  "language": "en",
  "allowExternalModels": false,
  "agentState": { "stateVersion": 7, "state": { "…": "…" } },
  "userContext": { "facts": [{ "key": "age_years", "value": 34 }], "caseSummaries": [] },
  "history": [{ "role": "user", "text": "…" }, { "role": "assistant", "text": "…" }]
}
```

Agents receive only the inputs listed in their `required_inputs` (agent registry). They never receive the
case object, and they never call the gate. `orchestration` does that.

Context is passed only as far as the agent registry allows (`context_access`, section 9.4):

* `agentState` is this agent's own saved state for this case. An agent never sees another agent's state.
* `userContext` holds **confirmed facts only**, and only when `rememberContext` is on. Proposed and rejected
  facts are never passed.
* `history` holds the last N chat-history entries of **this case** (N set per agent, default 20). It never
  includes other cases. Past cases appear only as their saved summaries.
* Before any of this is sent to Gemini, it must pass `BEFORE_LLM`, and `allowExternalModels` must be `true`.
  It is sent as JSON **data**, never mixed into instructions, the same way as the second opinion
  (MODEL_CONTEXT §3).

### 9.2 Agent result (agent to orchestration)

```json
{
  "requestId": "asm_3c…:model_inference",
  "agent": "lab_interpretation_agent",
  "status": "completed",
  "modelRuns": [{ "modelId": "dengue_cbc_ns1_model", "modelVersion": "v1.0.0", "outcome": "shadow" }],
  "signals": [],
  "missingInformation": ["ns1_antigen_test"],
  "uncertainty": "high",
  "fallbackApplied": "request_clinician_review",
  "sources": [],
  "newState": { "baseStateVersion": 7, "state": { "…": "…" } },
  "contextProposals": [{ "kind": "condition_history", "key": "long_term_condition", "value": "asthma", "sourceMessageId": "msg_005" }]
}
```

`orchestration` saves `newState` through the `context/` facade (schema check plus optimistic lock), and saves
`contextProposals` as `proposed` facts. An agent result whose step ended in a gate block or a `service_error`
saves neither, so state never reflects work the user did not see.

`status`: `completed`, `fallback` or `failed`. `signals` holds only postprocessed, approved `risk_signal`
values from `used` model runs. Today it is always empty.

### 9.3 Model plugin interface (`models/base/model_interface.py`)

```python
class ModelPlugin(Protocol):
    manifest: ModelManifest
    def validate_input(self, data: Mapping[str, Any]) -> None: ...    # raises InvalidModelInput
    def preprocess(self, data: Mapping[str, Any]) -> Any: ...         # unit conversion + featureMap
    def predict(self, processed: Any) -> Any: ...
    def postprocess(self, raw: Any) -> ModelOutput: ...               # never exposes class labels to users
    def validate_output(self, out: ModelOutput) -> None: ...
```

The `models/` facade gives `orchestration` exactly one call:
`run(input_type, inputs, *, pathway_hint) -> tuple[ModelRun, ...]`. It chooses models by the registry's
`inputType` and `diseasePathway`, so a new model needs no change outside its folder and the registry.

### 9.4 Agent registry (`orchestration/registry/agents.yaml`)

This follows the architecture's agent registry. It adds three fields:

* `checkpoint` names the gate checkpoint that must pass before the agent runs. The loader rejects any agent
  that has downstream model dependencies but no checkpoint.
* `state_schema` is the path to the JSON Schema of the agent's saved state, or `null` for a stateless agent.
* `context_access` lists what the agent may read: any of `agent_state`, `user_facts`, `case_summaries` and
  `history`, with `history_limit`. Anything not listed is not passed.

```yaml
intake_agent:
  checkpoint: new_answer
  state_schema: orchestration/agents/intake_agent/state.schema.json
  context_access: [agent_state, user_facts, history]
  history_limit: 20
safety_agent:
  checkpoint: null            # it is the gate
  state_schema: null
  context_access: []          # the gate reads case inputs only (safety rule 2, section 5.9)
```

A new agent is a new folder plus an entry here. It gets saved state and history with no change to `context/`.

### 9.5 `context/` facade

```python
def load_agent_state(user_id: str, case_id: str, agent: str) -> AgentState | None: ...
def save_agent_state(user_id: str, case_id: str, agent: str, state: Mapping[str, Any],
                     *, base_version: int, schema: Mapping[str, Any]) -> AgentState: ...   # raises StaleState
def confirmed_facts(user_id: str) -> tuple[Fact, ...]: ...          # empty when rememberContext is off
def case_summaries(user_id: str, *, limit: int) -> tuple[CaseSummary, ...]: ...
def propose_fact(user_id: str, proposal: FactProposal) -> Fact: ...  # always status=proposed
```

Every function takes `user_id` as its first argument, and every query filters by it. There is no function
that reads across users, so ownership cannot be skipped by mistake.

---

## 10. Traceability

| Requirement | Where it is met |
|---|---|
| No diagnosis, prescription or treatment | §4.3 "never contains", explanation filters at `BEFORE_FINAL_EXPLANATION`, §5.6 images |
| Emergency rules run before any generative AI | §5.3, §5.7: the gate runs first, synchronously, and urgent results return `200` immediately |
| Every downstream step runs through the gate (MODEL_CONTEXT §3) | §1.2 (only `orchestration` calls downstream steps), §5.7 checkpoint table |
| `engine_unavailable` is never `no_match` | §2.1, §8 |
| ER-04 third person, ER-11 reasons and mentions | §4.1 `clarificationReasons`, `mentions` |
| ER-06 `en`/`ur` messages | `language` on the case, `message.language` |
| ER-07 verified contacts only | §4.1 `emergencyContacts`, §5.1 |
| ER-08 retention, roles, audit reads | §3, §5.2 `DELETE`, §6.5, §7 |
| ER-09 audit degradation | §7 |
| ER-12 an unanswered clarification stays blocked | §4.2, §5.3 |
| ER-15 second opinion, consent | §3 consent, §4.1 `secondOpinion` |
| Plugin models: folder plus registry | §6.1 to §6.4, §9.3 |
| Disable, roll back, promote | §6.5, the kill switch; the rest go through PR and CI |
| Pickle risk, SHA-256 (`model.md` §5) | §6.2 loader rules |
| ENG-6.1 ownership, validation, secrets | §3, §5.3 to §5.6 validation rules, §9.5 (every context query is keyed by `userId`) |
| Chat history per user | §5.2 `GET /cases`, §5.3 `GET /cases/{id}/messages` (append-only, exact text shown) |
| Agent context saved per user | §5.9, §9.1, §9.2, §9.4 `state_schema` and `context_access`, §9.5 |
| Saved context never lowers urgency, and past symptoms never reach a new case's gate | §5.9 safety rules 1 to 3 |
| A model guess never becomes a remembered fact | §5.9 safety rules 4 and 5 (propose, then the user confirms) |

---

## 11. Decisions that need sign-off

| # | Decision | Owner | Proposed default |
|---|---|---|---|
| D1 | Mapping from safety status, confirmed inputs and model signals to `recommendedNextStep` and `urgency` | CLIN | unset, so Navigation returns `same_day_clinician_review` with `confidence: low` |
| D2 | `confidenceThreshold` for each model | CLIN | `null` (shadow only) |
| D3 | Is a doctor summary allowed while `matched`? | PROD + CLIN | yes, with the urgent message first |
| D4 | Sending user text to Gemini (`externalModelProcessing`) | PROD (ER-08) | off |
| D5 | Retention period for cases, images, reports and shadow outputs | PROD (ER-08) | not set, so nothing is deleted automatically yet |
| D6 | Upload size limits (10 MB reports, 15 MB images) | ENG | as stated |
| D7 | Anonymous sessions versus required accounts, and how sign-in attaches an anonymous `userId` | PROD | anonymous allowed |
| D8 | Retention for chat history, saved agent state, user facts and case summaries | PROD (ER-08) | history and agent state live as long as the case; facts and summaries until the user deletes them |
| D9 | The closed list of fact kinds and keys (§5.9), and whether `condition_history` is allowed at all | PROD + CLIN | as listed |
| D10 | Which confirmed facts are fed into a new case's gate (§5.9 rule 3) | CLIN (ER-13) | `age_years`, `pregnant` |

---

## 12. Building it (laws.md, Agent.md)

* Build one behaviour per TDD cycle. Each endpoint row and each rule in this contract is at least one RED test
  first. For example: `test_matched_message_returns_200_with_urgent_message`,
  `test_case_of_another_session_returns_404`,
  `test_engine_crash_returns_engine_unavailable_not_500`,
  `test_staging_model_output_never_appears_in_guidance`,
  `test_chat_history_of_another_user_returns_404`,
  `test_past_case_symptoms_are_not_evaluated_in_a_new_case`,
  `test_agent_proposal_is_not_used_until_the_user_confirms_it`.
* Contract tests use a FastAPI `TestClient`, with fakes for the engine, Gemini and models (see the
  `Downstream` fake in `tests/emergency/test_gate.py`).
* Import-boundary tests (§1.2) are written before the modules, like `test_independence.py`.
* The CI pipeline stays as it is: the full suite, then the gold scenario set. Any missed emergency still
  fails CI.
* Suggested order:
  1. `platform` (errors, health, sessions);
  2. `cases` and messages wired to the existing `SafetyGate`, with chat history. This gives a usable
     safety-only API;
  3. `context/`: agent state first (needed by the Intake Agent), then user facts and summaries;
  4. structured inputs;
  5. `models` registry (shadow only);
  6. assessments with templates;
  7. reports;
  8. images;
  9. knowledge and Gemini explanation;
  10. summary.
