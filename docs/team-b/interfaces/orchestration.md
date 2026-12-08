# Orchestration interface (draft)

**Status:** PROPOSED INTERFACE DRAFT - requires consumer/provider agreement before implementation.
**Owner:** Member 1.
**References:** [Member 1 assignment](../prompt-m1-gate-workflow.md), sections 8.1-10 and 13; [`docs/API_CONTRACT.md`](../../API_CONTRACT.md); [`MODEL_CONTEXT.md`](../../../MODEL_CONTEXT.md).

## Authority and status

The Member 1 and Member 2 assignments and the project ownership/process rules establish responsibilities and boundaries. API contract v1 is a **draft pending ENG/PROD sign-off**. References below to its sections record what that draft currently documents; they do not imply final contract approval.

The interface shapes and SCR scopes below are proposals. No shared type, Protocol, error type, or consumer/provider agreement is approved by this document. Shared changes require the SCR process and both team leads' approval.

## Existing documented boundary requirements

These are requirements in the assignments and API contract draft, not approvals of the interfaces in this sheet:

- Only `orchestration/` sequences agents and calls the Safety Gate or calls disease models, RAG, or Gemini to produce user guidance. Every downstream guidance step must pass the gate.
- Under Member 1 assignment §4 O3, orchestration accesses Team A cases, context, reports, and imaging through agreed Protocols in `contracts/protocols/`, never their implementation modules. Team A routes consume the `TurnService` Protocol.
- Team B modules communicate through their agreed `api.py` facades, not another Team B module's internals.
- `models/` imports contracts only and must not import `cases/`, `orchestration/`, or another Team A implementation. Models never receive a case or call the gate.
- `context/` imports nothing from orchestration or agents; agents do not write context directly.
- `safety/` imports nothing from outside `safety/`; `model_check/` imports safety types only. Under API contract §1.2, only `explanation/` and `model_check/` may import `google-genai`.
- Modules do not use cross-module foreign keys or read another module's tables. They refer to other modules by IDs and use the agreed interfaces.
- `platform/` must not import frozen `safety/` code for emergency contacts; the proposed O2 `ContactsProvider` seam is the documented solution.

## Proposed interface decisions

### Team A-facing `TurnService`

| Operation | Proposed interface / documented behavior | Status |
|---|---|---|
| `run_turn(case, checkpoint)` | Return the safety block, next action, follow-up question, and context proposals required by Member 1 assignment §11. | Exact frozen result fields depend on the 0.5/0.6 SCR. |
| Gate inputs | `SafetyGate` re-evaluates all inputs from `CaseStore` at every checkpoint; verified contacts only are included in the safety block. | Existing B1.1 requirement; implementation is absent. |
| Safety outcomes | `matched`, `needs_clarification`, and `engine_unavailable` return HTTP 200 with the safety message; never map `engine_unavailable` to `no_match` or an HTTP error. | Existing assignment/API contract draft requirement. |
| Gate failure | A gate crash maps to `engine_unavailable` (`engine_crashed`) and the generic urgent message; it never becomes `no_match`. | Existing B1.2 requirement; exact result fields depend on the shared contract. |
| Second opinion | Only use external processing when consent permits; when external processing is off, use rules only. Record status; model evidence never enters the user-facing safety block. | Existing B1.3 requirement; no consent/clinical policy is invented here. |

The application composition root is Team A-owned; Member 1 supplies the implementation but must not edit `platform/app.py`.

### Proposed shared contracts and Protocols

The contract package is shared-owned. Data contracts belong under `contracts/`; Protocols belong under the exact assignment location `contracts/protocols/`. The following is a dependency inventory and proposal, not an approved change to shared files.

#### Protocols and providers needed across B1/B3

| Contract/provider | Required operations or data, per the assignment | Consumer |
|---|---|---|
| `TurnService` (provided by M1) | `run_turn(case, checkpoint)` returns safety block, next action, follow-up question, and context proposals. | Team A routes A2.3, A4.3, A5.3 |
| `CaseStore` | Case inputs, settings, consent, and `get_owned_case`. | B1 and B3 |
| Login dependencies | `current_user`, `require_role`. Exact dependency injection types remain owned by Team A. | B2.6 and B3.3 |
| Chat history reader | Read the last N entries for this case only. | B3.2 |
| `ContextStore` | Agent state, confirmed facts, summaries, and `propose_fact`. | B3 |
| `ReportsFacade`, `ImagingFacade` | Confirmed fields with units; image type and quality. | B3 and B6 integration |
| `AuditFacade` | Workflow audit records. | B3 |
| `ContactsProvider` (proposed, O2) | Verified emergency contacts by country. | B1 |
| `ModelRegistry` / model facade | `input_schema(input_type)`, registered input types, `run(...)`, and image shadow hook. | B3.3 |
| `HealthProvider` | `health()` reports emergency engine, second opinion, model registry, and knowledge health. | B1/B2/B4 integration |
| Member 3 intake-follow-up facade | `intake_followup.next_question(...)`; exact signature is set at interface sync. | B1 `TurnService` |
| Member 3 knowledge, explanation, summary facades | Agreed facade operations only; exact types are set at interface sync. | B3.3 and merged integration |
| Assessment routes | `POST /api/v1/cases/{caseId}/assessments` and `GET /api/v1/cases/{caseId}/assessments/{assessmentId}`, exposed through `orchestration/routes.py`. | User-facing assessment flow, B3 |
| Summary routes | `POST /api/v1/cases/{caseId}/summary`, `GET /api/v1/cases/{caseId}/summary`, and `GET /api/v1/cases/{caseId}/summary.pdf`. Member 1 assignment lists these as an interface; API contract assigns summary behavior to the Summary Agent. Route/module ownership must follow OWNERSHIP and the M3 B6 handoff. | B6 / I3 |
| Admin model routes | `/admin/models/*` and `/admin/registry/reload`; full API paths are in API contract section 6.5 and provided by Member 2 B2.6. | Admins / B2.6 |

These are named dependencies, not permission to import another team's implementation module. Use a fake until the provider ships and the contract test passes.

#### Required Phase 0.5 data contracts

- `SafetyBlock` and its checkpoint/status representation.
- `TurnOutcome` and next-action types.
- Guidance types that cannot expose diagnosis, medication, disease probability, class labels, or raw model output.
- `ModelRun`/model outcome types needed by the assessment workflow.
- Agent request/result/state and context/fact types needed by B3.
- Opaque ID types/generator with the required prefixes: `case_`, `turn_`, `rpt_`, `img_`, `asm_`, `sum_`, `usr_`, `ev_`.
- Shared contract data/result types use frozen dataclasses; enums use `str`-Enum types, as required by Member 1 assignment §10.
- Shared error types needed at the API boundary.

Current corresponding modules include `contracts/safety_block.py`, `turn.py`, `next_action.py`, `guidance.py`, `model_runs.py`, `agents.py`, `facts.py`, `ids.py`, and `errors.py`; they are structure-only.

#### Proposed Phase 0.6 Protocols

- `TurnService` - provided by Member 1; consumed by Team A.
- `CaseStore` - consumed by B1/B3 for owned case inputs, settings, consent, and case ownership.
- `ContextStore` - consumed by B3 for state, confirmed facts, summaries, and proposals.
- `ReportsFacade` and `ImagingFacade` - consumed by relevant report/image workflow steps.
- `AuditFacade` - consumed for workflow audit records.
- `ModelRegistry` and `HealthProvider` - shared boundary types consumed by model/gate integration.
- `ContactsProvider` - proposed in the assignment's O2 to keep Team A from importing frozen `safety/` code.

`ContactsProvider` has no current protocol module. Exact method signatures, argument/result dataclasses, and error mapping remain **NEEDS AGREEMENT** and must be reconciled with the API contract draft after its required sign-off. No approval is implied.

### Proposed Phase 0.5/0.6 Shared Change Request scopes

| SCR | Draft scope | Evidence/tests named by the assignment | Approval required |
|---|---|---|---|
| 0.5 - contracts | Add the minimal frozen contract types/enums for safety block, turn outcome, next action, guidance, model runs, agent/fact types, IDs, and errors. Candidate shared paths: `backend/src/generaldoctor/contracts/` and `backend/tests/contracts/`. | `test_safety_block_has_lowercase_checkpoint`; `test_engine_unavailable_next_action_is_show_urgent_message_and_retry`; `test_guidance_type_has_no_field_for_probability_or_class_label`; `test_ids_are_prefixed_and_not_sequential`. | Both team leads under the shared-file SCR process; downstream shape review before merge. |
| 0.6 - Protocols | Add the Protocols listed above, including the proposed `ContactsProvider`, plus API-boundary error types to be agreed through the SCR against the draft API contract. Candidate paths: `backend/src/generaldoctor/contracts/protocols/` for Protocols and `backend/src/generaldoctor/contracts/` for shared error types; tests under `backend/tests/contracts/`. | Provider contract tests must be applicable to both fakes and real implementations; exact new test names are **NEEDS AGREEMENT**. | Both team leads under the shared-file SCR process; consumers review/accept the interfaces. |

These are drafts only. No shared file has been edited and no approval is asserted.

## Existing assignment requirements retained for B1/B3

- **B1.1:** `SafetyGate`/`CaseSafetyContext` from the existing frozen safety package; `CaseStore`; `ContactsProvider`; re-evaluate all case inputs at every checkpoint and include verified contacts only.
- **B1.2:** map gate crashes to `engine_unavailable` (`engine_crashed`) and the generic urgent message; never `no_match`.
- **B1.3:** second-opinion status and consent/external-processing boundary; rules only while external processing is off; model evidence is never included in the user-facing block.
- **B1.5:** extend Member 3's Phase 0.7 boundary helper. Tests must establish that only orchestration calls the gate and calls models, RAG, or Gemini for user guidance, and that models do not import cases. Preserve the broader existing boundaries above: Protocol-only cross-team access; Team B facade-only access; no cross-module table reads or foreign keys; context/agent separation; safety/model_check import restrictions; and the `google-genai` import restriction. The assignment's named first test is `test_only_orchestration_imports_the_safety_gate`; do not infer additional test names from this list.
- **B3.1:** agent registry fields `checkpoint`, `state_schema`, `context_access`, and `history_limit`; create the 11 initial stubs and base class before teammate agent blocks.
- **B3.2:** `AgentRequest`/result and `ContextStore`; pass only required inputs, confirmed facts only when `rememberContext` is on, the last N messages of this case, and never another agent's state.
- **B3.3:** synchronous gate at `BEFORE_DISEASE_MODEL`: HTTP 200 `blocked` or HTTP 202 `running`; each background step runs through `SafetyGate.run_guarded`. A late input must be seen by remaining checkpoints.
- **B3.4:** `ContextStore` save/proposal behavior, restricted to completed user-visible steps.
- **B3.5:** while D1 is unset, use `same_day_clinician_review` with `confidence: low`; never use `high` while unmapped. Other clinical mappings remain null/draft until CLIN supplies them.
- **B3.6 (M1-owned subset):** `safety`, `navigation`, and `audit` agent folders, each with its own state schema, tests, and fallback test. Member 2 and Member 3 own their separate agent entries.

Until provider facades are agreed and implemented, tests use fakes. All precise types not explicitly specified by the source assignments or API contract draft remain **NEEDS AGREEMENT**. No shared type is treated as approved here.

## Approvals and blockers

- **Pending:** API contract v1 remains a draft pending ENG/PROD sign-off. No error types or shared Protocol shapes are described here as finally approved.
- Member 2 and Member 3 must read and accept this Team B interface under the interface-sync rule; Member 3 is the assigned reviewer of Member 1 work. Team A's `TurnService` consumer must accept the cross-team Protocol through interface review and provider contract tests.
- Shared types/Protocols require the two SCRs and both team leads' approval.
- Member 1 cannot self-approve. These independent reviews are separate from SCR and team-lead approval.
- Safety-path changes require an independent Sentinel pass.
- No implementation, shared contract edit, or clinical decision is made by this draft.
