# Shared Change Request: Phase 0.6 Protocols and shared errors (draft)

**Status:** PROPOSED - NOT APPROVED; this draft authorizes no shared-file change.  
**Author:** Member 1 (Gate and Workflow Lead).  
**Scope:** Phase 0.6 Protocols under `contracts/protocols/` and shared error types in `contracts/errors.py`.  
**Phase 0.5 data contracts are excluded from this SCR.**

## References and authority

- [Member 1 assignment](../prompt-m1-gate-workflow.md), especially §§3, 8.1, 9-11, 13.
- [Orchestration interface draft](../interfaces/orchestration.md).
- [Phase 0.5 contracts SCR](./phase-0-5-contracts.md) (separate proposal; not changed or approved here).
- [API contract draft](../../API_CONTRACT.md), especially §§1.1-1.2, 2.1, 3, 4, 5.3-5.9, 6.4-6.5, 7-9.
- [Agent.md](../../../Agent.md), [laws.md](../../../laws.md), [roles.md](../../../roles.md), [Signals.md](../../../Signals.md), and [OWNERSHIP.toml](../../../OWNERSHIP.toml).

The API contract remains proposed, pending ENG review and PROD sign-off. Its contents below are requirements documented by that draft, not evidence that the contract or any interface has final approval.

## 1. Request and scope

Prepare, for review, the Phase 0.6 shared boundary contracts assigned to Member 1:

- `TurnService`
- `CaseStore`
- `ContextStore`
- `ModelRegistry`
- `HealthProvider`
- `ReportsFacade`
- `ImagingFacade`
- `AuditFacade`
- `ContactsProvider` (proposed to address O2)
- Shared error types in `backend/src/generaldoctor/contracts/errors.py`

Protocol definitions are proposed for `backend/src/generaldoctor/contracts/protocols/`. The provider module may be owned by Team A, Team B Member 2, or Member 1 while the Protocol file itself remains **shared-owned**. Provider ownership, Protocol authorship, and consumer responsibility are distinct.

The Phase 0.6 SCR may change only the shared contract/Protocol and contract-test paths explicitly accepted in the final SCR review. No such changes are authorized by this draft.

## 2. Phase boundary: 0.5 versus 0.6

| Phase | Scope | Status in this document |
|---|---|---|
| **0.5 - data contracts** | Frozen data/result types, `str`-Enums, ID generator, including `ModelRun` and guidance types. The existing [Phase 0.5 SCR](./phase-0-5-contracts.md) is a separate proposal. | Referenced as a prerequisite only; no fields, types, or tests are redefined here. |
| **0.6 - interfaces** | Protocols listed in §1, including `ModelRegistry` and `HealthProvider`, and shared API-boundary error types. | Proposed work of this SCR; signatures and unresolved behaviors remain **NEEDS AGREEMENT**. |
| **Team A platform behavior** | HTTP exception handling and mapping shared error types to `application/problem+json`. | Team A responsibility; not implemented or assigned to Member 1 by the Phase 0.6 error-types requirement. |

Member 2 B2.1 and Member 3 B5.4 depend on the agreed Phase 0.5 `ModelRun` and guidance contracts **and** the Phase 0.6 `ModelRegistry` and `HealthProvider` Protocols. This SCR alone does not unblock either implementation. M1 B1/B3 and Team A consumers also depend on the relevant agreed Protocols and provider implementations.

## 3. Shared-file inventory proposed for review

`OWNERSHIP.toml` marks `backend/src/generaldoctor/contracts/` and `backend/tests/contracts/` as shared. The listed Protocol source files exist as structure-only stubs. `ContactsProvider` has no corresponding Protocol file. `backend/tests/contracts/` currently contains only `__init__.py`.

| Proposed action | Candidate shared path | Contents in scope |
|---|---|---|
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/turn_service.py` | `TurnService` Protocol. |
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/case_store.py` | `CaseStore` Protocol. |
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/context_store.py` | `ContextStore` Protocol. |
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/model_registry.py` | `ModelRegistry` Protocol. |
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/health.py` | `HealthProvider` Protocol. |
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/reports_facade.py` | `ReportsFacade` Protocol. |
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/imaging_facade.py` | `ImagingFacade` Protocol. |
| Modify existing stub | `backend/src/generaldoctor/contracts/protocols/audit_facade.py` | `AuditFacade` Protocol. |
| Create, filename proposed | `backend/src/generaldoctor/contracts/protocols/contacts_provider.py` | `ContactsProvider` Protocol for O2. Confirm filename during review; no signature is inferred. |
| Modify existing stub | `backend/src/generaldoctor/contracts/errors.py` | Shared domain/API-boundary error types, based on the documented API contract §8 and decisions recorded in §5. |
| Create, path proposed | `backend/tests/contracts/test_phase_0_6_protocols.py` | Contract-focused tests agreed for this SCR. The filename and exact cases require review; no test function names are prescribed here. |

No other file is proposed. If review requires another shared file, first add it to the SCR, secure approval for the revised scope, and only then change it.

## 4. Interface-by-interface requirements and evidence

For each entry, the **provider/module owner** is taken from the assignment and API contract. The Protocol file is shared-owned. All signatures, return annotations, optionality, and error behavior not explicitly stated by cited sources are **NEEDS AGREEMENT**. The test descriptions below identify properties to verify, not invented test names or method signatures.

### 4.1 `TurnService`

- **Provider / implementation owner:** Team B, Member 1 (`orchestration/`).
- **Consumers:** Team A case, report, and imaging routes (assignment §11 identifies A2.3, A4.3, A5.3); Team A's composition root injects the implementation.
- **Existing Protocol file:** [`turn_service.py`](../../../backend/src/generaldoctor/contracts/protocols/turn_service.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 documents `run_turn(case, checkpoint)` returning a safety block, next action, follow-up question, and context proposals. Assignment B1.1 requires all case inputs to be re-evaluated at each checkpoint and verified contacts only. B1.2 and API contract §§2.1, 4.1-4.2 require `engine_unavailable` to remain an HTTP 200 safety outcome, never `no_match`, with urgent guidance. API contract §5.3 says an unanswered clarification does not open the gate.
- **Missing / unresolved:** Protocol typing for `case` and `checkpoint`, exact result type and fields, follow-up representation, context-proposal type, exceptions, and the mechanism for obtaining current case inputs: **NEEDS AGREEMENT**. The method name/arguments above are the assignment's documented expression, not a fully agreed Python signature.
- **Contract tests should verify:** an implementation and fake satisfy the agreed Protocol; the result can carry the agreed safety block/next action/follow-up/context-proposal concepts; safety outcomes preserve documented semantics; gate evaluation uses all case inputs at each checkpoint; clarification does not proceed prematurely. Exact fixtures and annotations await agreement.

### 4.2 `CaseStore`

- **Provider / implementation owner:** Team A (`cases/`).
- **Consumers:** Member 1 orchestration for B1 and B3.
- **Existing Protocol file:** [`case_store.py`](../../../backend/src/generaldoctor/contracts/protocols/case_store.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 requires case inputs, settings, consent, and `get_owned_case`. API contract §§3 and 5.2-5.3 require case ownership checks and current-case history/input behavior; a case belonging to another user is not disclosed (404 at the HTTP boundary).
- **Missing / unresolved:** Exact Protocol methods, argument/return types, case/context data representation, not-found/unauthorized error representation, and transaction or freshness guarantees: **NEEDS AGREEMENT**. No direct import of Team A's `cases/` implementation by orchestration is permitted; consumers depend on the shared Protocol.
- **Contract tests should verify:** the provider fake and real implementation conform to the accepted Protocol; owned-case access and required case inputs/settings/consent are available through that seam; a cross-user access scenario cannot disclose the resource. Exact exception and return conventions remain pending.

### 4.3 `ContextStore`

- **Provider / implementation owner:** Team A (`context/`).
- **Consumers:** Member 1 orchestration for B3; agents receive context only as mediated by orchestration and the agreed context boundary.
- **Existing Protocol file:** [`context_store.py`](../../../backend/src/generaldoctor/contracts/protocols/context_store.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 names agent state, confirmed facts, summaries, and `propose_fact`. API contract §§5.9 and 9.5 document per-agent/per-case state, confirmed user facts, case summaries, proposals that remain proposed until user confirmation, and schema validation/optimistic locking for state.
- **Missing / unresolved:** Method signatures, types, state version/error representation, schema representation, optionality, and which of the documented API-contract operations belong on this Protocol versus another facade: **NEEDS AGREEMENT**. The assignment's `ContextStore` list is not a complete signature specification.
- **Contract tests should verify:** agreed context operations preserve per-user/case/agent scoping; only confirmed facts are supplied as confirmed context; proposed facts remain proposals; state validation/concurrency behavior is enforced where the accepted contract assigns it. Exact call shapes and error types await agreement.

### 4.4 `ModelRegistry`

- **Provider / implementation owner:** Team B, Member 2 (`models/`).
- **Consumers:** Member 1 orchestration / B3.3; Team A structured-input and image consumers named in assignment §11 (A4 and A6.3).
- **Existing Protocol file:** [`model_registry.py`](../../../backend/src/generaldoctor/contracts/protocols/model_registry.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 documents `input_schema(input_type)`, registered input types, `run(...)`, and an image shadow hook. API contract §§5.4, 6.3-6.5 documents registry-declared input types, schemas, model outcomes, shadow-only handling, and admin operations. API contract §9.3 documents the models facade's `run(input_type, inputs, *, pathway_hint) -> tuple[ModelRun, ...]`; exact interface alignment with the Protocol must be reviewed. `ModelRun` itself is a Phase 0.5 data contract, not defined by this SCR.
- **Missing / unresolved:** Protocol method set, input/output annotations, registered-type representation, image-hook shape, failure signaling, and reconciliation of the assignment wording with API contract §9.3: **NEEDS AGREEMENT**. No model is approved or promoted by this SCR.
- **Contract tests should verify:** agreed registry methods accept/return the Phase 0.5 types; declared input types and schema behavior match the accepted contract; shadow/fallback and unavailable behavior do not expose raw output to users; provider fake and implementation both pass. Do not load model artifacts for Protocol contract tests.

### 4.5 `HealthProvider`

- **Provider / implementation owner:** Each module provides its own health information; the assignment does not establish one exclusive provider owner.
- **Consumers:** Team A platform health endpoint (assignment §11, A1.3) and integration health reporting across emergency engine, second opinion, model registry, and knowledge.
- **Existing Protocol file:** [`health.py`](../../../backend/src/generaldoctor/contracts/protocols/health.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 names `health()` and the components `emergencyEngine`, `secondOpinion`, `modelRegistry`, and `knowledge`. API contract §7 documents component health and overall unavailable behavior when `emergencyEngine` is not `ok`.
- **Missing / unresolved:** Whether there is one aggregate Protocol or component-level providers, method signature, result types/status values, optional component representation, and failure semantics: **NEEDS AGREEMENT**. Do not assume one module owns all reported component health.
- **Contract tests should verify:** implementations/fakes meet the agreed health result contract; documented components and degraded/unavailable distinctions can be represented; an emergency-engine failure is not represented as healthy. Exact shape and aggregation responsibility remain open.

### 4.6 `ReportsFacade`

- **Provider / implementation owner:** Team A (`reports/`).
- **Consumers:** Member 1 assessment workflow as needed under B3; the assignment also names report fields for B3/B6 integration.
- **Existing Protocol file:** [`reports_facade.py`](../../../backend/src/generaldoctor/contracts/protocols/reports_facade.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 says reports provide confirmed fields with units. API contract §§5.5 and 5.7 require report extraction/confirmation, prevent unconfirmed report values from reaching a model, and retain safety evaluation over report text/details.
- **Missing / unresolved:** Operations, input/return types, status/error behavior, and whether safety input retrieval belongs on this facade or `CaseStore`: **NEEDS AGREEMENT**.
- **Contract tests should verify:** only confirmed report-derived fields are exposed to model-consuming workflow steps; field units and confirmation state are represented as required by the accepted contract; fake and real provider satisfy the same Protocol. Exact method calls remain pending.

### 4.7 `ImagingFacade`

- **Provider / implementation owner:** Team A (`imaging/`).
- **Consumers:** Member 1 workflow as needed under B3; Member 3 B6/summary integration where the assignment names image data.
- **Existing Protocol file:** [`imaging_facade.py`](../../../backend/src/generaldoctor/contracts/protocols/imaging_facade.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 names image type and quality. API contract §§5.6 and 6.4 documents image metadata/quality and states that user-facing image interpretation is excluded; image model output may be shadow-only.
- **Missing / unresolved:** Operations, image reference/type/quality data types, optionality, and failure behavior: **NEEDS AGREEMENT**.
- **Contract tests should verify:** the agreed facade can expose image type/quality metadata without exposing image-model diagnostic output as user guidance; fake and real provider conform. No image inference is part of this Protocol SCR.

### 4.8 `AuditFacade`

- **Provider / implementation owner:** Team A (`audit/`).
- **Consumers:** Member 1 B3 workflow for workflow audit records.
- **Existing Protocol file:** [`audit_facade.py`](../../../backend/src/generaldoctor/contracts/protocols/audit_facade.py), structure-only.
- **Supported requirement:** Member 1 assignment §11 names workflow audit records. API contract §§3, 5.3, and 7 document request/audit records, audit reads, and that audit failure must not block or delay urgent guidance.
- **Missing / unresolved:** Operations, record types, write/read outcomes, error signaling, and retry/outbox responsibilities: **NEEDS AGREEMENT**. No guarantee that the Protocol itself supplies durable retries is inferred.
- **Contract tests should verify:** agreed audit operations carry only agreed audit data; failures are surfaced according to the agreed contract and do not convert/delay a safety outcome; the provider fake and implementation conform. Exact failure-recovery behavior remains open.

### 4.9 `ContactsProvider`

- **Provider / implementation owner:** Member 1 orchestration wraps the existing frozen safety contacts logic; Team A owns the platform emergency-contacts route and consumes the Protocol.
- **Existing Protocol file:** None. A candidate new path is listed in §3; its filename is proposed.
- **Supported requirement:** Member 1 assignment O2 and §11 require a Protocol for verified emergency contacts by country so `platform/` does not import `safety/`. B1.1 includes verified contacts only. API contract §§4.1 and 5.1 require verified, unexpired contacts for the selected country, or `null`/empty behavior as specified at the relevant response boundary; no country is inferred.
- **Missing / unresolved:** Operation name/signature, country type, contact data type, distinction between no verified contacts and provider failure, and error behavior: **NEEDS AGREEMENT**.
- **Contract tests should verify:** the provider seam returns only verified, unexpired contacts for the explicitly supplied country; missing contacts do not result in a guessed number; Team A platform depends on the Protocol, not `safety/`. Exact return shape remains pending.

### 4.10 Shared error types in `contracts/errors.py`

- **Shared type author/owner:** Shared contract path; Member 1 is assigned to author the Phase 0.6 SCR and shared error types.
- **Platform mapping owner:** Team A (`platform/`) owns translation of the agreed shared errors to `application/problem+json`. Member 1's assignment is for shared error types; it does not assign implementation of platform mapping to Member 1.
- **Consumers:** Team A platform boundary and module routes that raise/handle domain errors; Team B modules may use agreed shared errors at the boundary.
- **Existing file:** [`errors.py`](../../../backend/src/generaldoctor/contracts/errors.py), structure-only. The API contract §8 lists documented HTTP codes and error codes; its status remains draft.
- **Supported requirement:** Member 1 assignment §10 includes “the error types the platform turns into `problem+json`.” API contract §8's draft example contains `type`, `title`, `status`, `code`, `detail`, `requestId`, and an `errors` array. The same section documents these code/status pairs:

  | HTTP status | Documented error codes |
  |---|---|
  | 400 | `malformed_request` |
  | 401 | `unauthenticated` |
  | 403 | `forbidden` |
  | 404 | `not_found` |
  | 409 | `idempotency_conflict`, `case_closed`, `fact_not_proposed` |
  | 413 | `payload_too_large` |
  | 415 | `unsupported_media_type` |
  | 422 | `invalid_input`, `invalid_structured_input`, `unknown_input_type`, `consent_required` |
  | 429 | `rate_limited` |
  | 500 | `internal_error` |

  These are documented by a draft API contract, not finalized error types or approvals. Safety outcomes are explicitly not HTTP errors (§§2.1, 8).
- **Missing / unresolved:** Error class design, attributes/types, which shared exceptions correspond to documented codes, how transport status is carried, whether `errors` is optional, per-error fields, and mapping edge cases: **NEEDS AGREEMENT**. Do not implement or specify the platform adapter here.
- **Contract tests should verify:** shared types can represent only the accepted error information and do not treat safety outcomes as transport errors; Team A separately tests its mapping against the accepted API error contract. Exact class names and expected mapping cases require agreement and the API contract's required sign-off.

## 5. Open decisions

1. Confirm the shared Protocol file list and the proposed `contacts_provider.py` path.
2. Resolve exact Protocol methods/signatures, annotations, return types, optionality, and error behavior wherever this SCR marks **NEEDS AGREEMENT**.
3. Decide whether `HealthProvider` is one aggregate protocol or a component-level boundary; identify how the API contract's health components are assembled.
4. Reconcile the `ModelRegistry` requirements in Member 1 assignment §11 with the model-facade operation in API contract §9.3; ensure both use the Phase 0.5 `ModelRun` type without redefining it.
5. Decide the `CaseStore` / `ReportsFacade` boundary for report text and confirmed fields, without bypassing module facades or duplicating data ownership.
6. Decide how audit failure is represented at the Protocol boundary while preserving urgent guidance; do not infer retry, outbox, or durability guarantees.
7. Agree the shared error type model and its relation to the draft API contract §8. Team A must separately agree and implement the platform `problem+json` mapping.
8. Confirm contract-test locations and behaviors for each provider. No exact Phase 0.6 test names are supplied by the assignments.
9. Obtain the API contract's ENG/PROD review/sign-off for any disputed contract behavior before treating the draft API examples as final.

Until decided, do not silently select a signature, result shape, optionality, or failure behavior.

## 6. Dependencies and handoffs

| Work | Required Phase 0.5 dependency | Required Phase 0.6 dependency | Handoff / consumer |
|---|---|---|---|
| Member 2 B2.1 | `ModelRun` and related model data contracts | `ModelRegistry`, `HealthProvider` | M1 provides agreed shared contracts; M2 reviews registry/health shapes as Downstream Advocate under the Member 2 assignment. |
| Member 3 B5.4 | `ModelRun` and guidance contracts | `ModelRegistry`, `HealthProvider` | M1 provides agreed shared contracts; M3 consumes accepted shapes. |
| Member 1 B1 | Safety/turn/next-action contracts | `TurnService`, `CaseStore`, `ContactsProvider`, relevant `HealthProvider` seam | Team A owns CaseStore provider and platform endpoint; M1 owns orchestration implementation/wrapper. |
| Member 1 B3 | Agent/state/fact/guidance/ModelRun contracts | `CaseStore`, `ContextStore`, `ModelRegistry`, `HealthProvider`, `ReportsFacade`, `ImagingFacade`, `AuditFacade` as needed | Team A owns its provider modules; M2 owns models provider; M1 orchestrates through Protocols. |
| Team A case/report/imaging routes | Turn and safety result contracts | `TurnService` | Team A consumes M1's provider Protocol; platform composition root remains Team A-owned. |
| Team A structured input/image consumers | Phase 0.5 `ModelRun` | `ModelRegistry` | Team A uses the agreed shared interface, not the models implementation module. |
| Team A platform health | Health result types, if included in Phase 0.5 | `HealthProvider` | Team A owns HTTP endpoint and aggregation/mapping behavior unless separately agreed. |
| Team A platform error handling | Any shared error-data types agreed in this SCR | Error types in `contracts/errors.py` | Team A owns mapping shared errors to `problem+json`. |
| Team A emergency contacts route | Safety/contact data contract | `ContactsProvider` | M1's orchestration wrapper prevents a direct `platform/` to `safety/` dependency. |

Use contract-tested fakes until real providers are available, as required by `Agent.md` Article IV and Member 1 assignment §3.

## 7. Review, Sentinel, and approval requirements

| Reviewer / approver role | Required action | Status |
|---|---|---|
| Member 1 | Author the Phase 0.6 SCR; do not self-review or approve it. | Assigned; this draft is not approval. |
| Member 3 | Primary reviewer of Member 1 work under the review rotation; review this SCR and its interface consistency. | Pending. |
| Member 2 | Peer review before team-lead submission; review `ModelRegistry`, `HealthProvider`, and `ModelRun`/guidance compatibility as Downstream Advocate per the Member 2 assignment. | Pending. |
| Affected Team A consumers/providers | Accept the interfaces they provide or consume, including `TurnService`, case/context/report/imaging/audit facades, contacts, health, and error boundary as applicable. | Pending; acceptance is not inferred from this draft. |
| Both team leads | Approve the shared-file SCR before shared paths change; both teams merge the same approved shared commit. | Required; no approval recorded here. |
| Independent Sentinel | Review any scope that affects safety outcomes, gate use, emergency contacts, model use in guidance, user data, or safety boundaries; record a pass or blocking objection. | Required where applicable by `roles.md` rule 8 and Member 1 assignment §8.1 rule 5; no identity or approval is presumed. |
| ENG and PROD | Review/sign off API contract behavior where an unresolved decision depends on that draft. | Pending per API contract status. |

Reviewer notes, consumer acceptance, Sentinel review, and team-lead SCR approvals are separate requirements; one does not substitute for another. The author may not approve their own work (`roles.md` rule 7; `Signals.md` rule 3).

## 8. TDD and acceptance evidence

This is a documentation proposal and has no implementation or test result. Once this SCR is reviewed and approved, implementation must follow the project TDD gates:

1. Finalize the one-behavior-at-a-time test plan for each agreed Protocol/error behavior. Test names are not prescribed here.
2. For each behavior, add one test first and record a RED failure for the missing behavior; do not alter production code before RED (LAW-TDD-001, 004-005).
3. Implement the minimum behavior. Provider contract tests must be applicable to both a fake and the real provider (Member 1 assignment §3.7 and `Agent.md` Article IV).
4. Run the entire backend suite, gold set, architecture-boundary tests, and a genuinely functioning ownership guard after GREEN and REFACTOR (LAW-TDD-009). Report output; do not call a stub's zero exit a pass.
5. Preserve safety constraints: `engine_unavailable` remains an HTTP 200 safety outcome; errors in later workflow steps are not safety verdicts; no diagnosis, prescriptions, medication changes, or unapproved clinical values are introduced.
6. Submit the exact diff and evidence for independent review. A shared-file change proceeds only within the approved file scope, after both team leads approve; both teams merge the same approved commit.

## 9. Exclusions

- Phase 0.5 frozen data contracts, `ModelRun`, guidance types, ID generator, and the four Phase 0.5 test names. These remain exclusively in the separate Phase 0.5 SCR.
- Platform `problem+json` adapter implementation, platform routes, and application composition-root changes; these are Team A-owned.
- Production implementation or tests before the Phase 0.6 SCR is approved.
- Changes to `safety/`, `model_check/`, model artifacts, model training/inference, clinical thresholds/mappings/wording, and model promotion.
- Any claim that a reviewer, consumer, Sentinel, ENG/PROD, or team lead has approved this draft.

## 10. Traceability

| Requirement | Location in this SCR |
|---|---|
| Member 1 assignment §10: Phase 0.6 Protocol list and shared error types | §§1, 3, and 4 |
| Member 1 assignment §11: provided and consumed interfaces | §§4 and 6 |
| Member 1 assignment O2: `ContactsProvider` seam | §§3, 4.9, and 6 |
| Member 1 assignment §8.1: ownership, interface sync, review rotation, SCR approvals | §§1, 3, and 7 |
| Member 2 assignment §10: review ModelRun/ModelRegistry/HealthProvider and raise objections if §6.4 cannot be expressed | §§4.4-4.5, 6, and 7 |
| API contract §1.2: module boundaries and Protocol-only cross-team access | §§4 and 8 |
| API contract §§2.1, 4.1-4.2, 5.3, 5.7: safety outcomes and gate behavior | §4.1 |
| API contract §§3, 5.9, 9.5: ownership, context, state, and proposals | §§4.2-4.3 |
| API contract §§5.4-5.6, 6.4-6.5, 9.3: registry, reports, imaging, and model-run boundary | §§4.4, 4.6-4.7 |
| API contract §7: health behavior | §4.5 |
| API contract §8: shared error data and HTTP error catalog | §4.10 |
| `OWNERSHIP.toml` / ENG-8.1: shared contract ownership and no cross-module implementation imports | §§1, 3, and 8 |
| `Agent.md` LAW-TDD-001–011: test-first and evidence gates | §8 |

## 11. Approval status

**PROPOSED - NOT APPROVED.** No Protocol signature, shared error type, consumer agreement, Sentinel result, API contract sign-off, or team-lead approval is granted or claimed by this document. Do not modify shared contract files on the basis of this draft alone.
