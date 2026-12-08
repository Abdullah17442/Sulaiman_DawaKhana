# Shared Change Request: Phase 0.5 contracts (draft)

**Status:** PROPOSED - NOT APPROVED; no shared-file change is authorized by this draft.  
**Author:** Member 1 (Gate and Workflow Lead).  
**Shared paths:** `backend/src/generaldoctor/contracts/` and `backend/tests/contracts/`.  
**Scope:** Phase 0.5 data contracts only. Phase 0.6 Protocols are explicitly out of scope.

## References

- [Member 1 assignment](../prompt-m1-gate-workflow.md)
- [Orchestration interface draft](../interfaces/orchestration.md)
- [ADR-1 draft](../adr/ADR-1-gate-composition.md)
- [API contract draft](../../API_CONTRACT.md)
- [Agent.md](../../../Agent.md), [laws.md](../../../laws.md), [roles.md](../../../roles.md), and [Signals.md](../../../Signals.md)
- [OWNERSHIP.toml](../../../OWNERSHIP.toml)

## 1. Request and authority

Implement the minimum shared frozen data contracts, `str`-Enum types, and opaque ID generator required by Member 1 assignment §10 and the current API contract draft. This document proposes scope for review; it does not approve any field, signature, clinical mapping, or shared-file edit.

The original Member 1 assignment is authoritative for phase ownership. It assigns shared error types that the platform maps to `problem+json` to Phase 0.6; it does not assign Member 1 implementation of the platform mapping. The orchestration interface draft also mentions shared errors under Phase 0.5; that is a scope discrepancy to resolve for Phase 0.6. This SCR follows the assignment and excludes errors. That discrepancy does not automatically block unrelated Phase 0.5 contract work.

The API contract remains a draft pending ENG review and PROD sign-off. Its examples below are source material, not final approvals.

## 2. Proposed shared-file inventory

All paths below are shared-owned under `OWNERSHIP.toml`. Existing contract modules are documented as structure-only; the test directory currently contains only `__init__.py`.

| Action | Exact path | Proposed contents |
|---|---|---|
| Modify existing stub | `backend/src/generaldoctor/contracts/safety_block.py` | Frozen `SafetyBlock` and any nested data types required to represent the documented user-safe block. |
| Modify existing stub | `backend/src/generaldoctor/contracts/turn.py` | Frozen turn outcome/result types required by the assignment and API contract. |
| Modify existing stub | `backend/src/generaldoctor/contracts/next_action.py` | `str`-Enum type for the documented next-action values. |
| Modify existing stub | `backend/src/generaldoctor/contracts/guidance.py` | Frozen guidance types and only source-supported enum values. |
| Modify existing stub | `backend/src/generaldoctor/contracts/model_runs.py` | Frozen `ModelRun` and model-output type(s) only to the extent their fields are specified below. |
| Modify existing stub | `backend/src/generaldoctor/contracts/agents.py` | Frozen agent request, result, and state contract types. |
| Modify existing stub | `backend/src/generaldoctor/contracts/facts.py` | Frozen fact, fact-proposal, and case-summary contract types needed by B3. |
| Modify existing stub | `backend/src/generaldoctor/contracts/ids.py` | Opaque ID generator supporting the eight required prefixes below. |
| Create proposed test file | `backend/tests/contracts/test_phase_0_5_contracts.py` | The four required contract tests listed in §6. The filename is proposed; confirm it during SCR review. |

No other files are proposed for this SCR. In particular:

- `backend/src/generaldoctor/contracts/errors.py` is reserved for Phase 0.6, per Member 1 assignment §10.
- `backend/src/generaldoctor/contracts/protocols/` is Phase 0.6 and is not changed here.
- `backend/src/generaldoctor/contracts/__init__.py`, `backend/src/generaldoctor/contracts/README.md`, and `backend/tests/contracts/__init__.py` are not proposed for change.
- `backend/tests/architecture/test_contracts_boundaries.py` is outside this SCR; the assignment places boundary-helper work in Phase 0.7.

If review finds an additional necessary file, add it to the SCR and obtain approval before modifying it.

## 3. Proposed contract contents

All data/result objects in this scope must use frozen dataclasses, and enum classes must derive from `str` and `Enum`, as required by Member 1 assignment §§1 and 10 and `Agent.md` Article IV. Exact Python field annotations, nested type names, serialization details, and optionality not stated below are **NEEDS AGREEMENT**; do not infer them from JSON examples.

### 3.1 Safety and turn contracts

| Type | Source-supported fields or behavior | Unresolved details |
|---|---|---|
| `SafetyBlock` | API contract §4.1 lists `evaluationId`, `checkpoint`, `status`, `explanationsAllowed`, `message`, `messages`, `clarificationReasons`, `mentions`, `emergencyContacts`, `ruleSetVersion`, `clinicalApprovalStatus`, `secondOpinion`, and `retryAllowed`. `checkpoint` is the lowercase value of the gate checkpoint. `message` is null only for `no_match`. Safety outcomes `matched`, `needs_clarification`, and `engine_unavailable` are normal HTTP 200 responses with the safety message. | Python types and nested frozen types; the exhaustive checkpoint set; exact nullability and validation; which fields are omitted versus null: **NEEDS AGREEMENT**. |
| `TurnOutcome` / `TurnResult` | Member 1 assignment §11 requires `TurnService.run_turn(case, checkpoint)` to return a safety block, next action, follow-up question, and context proposals. API contract §5.3 shows `caseId`, `turnId`, `safety`, `nextAction`, `followUp`, `assistantMessages`, and `contextProposals`. | Whether both names represent distinct types or one internal outcome and one response type; exact fields beyond the cited contract; types, nullability, and mapping between them: **NEEDS AGREEMENT**. |
| `NextAction` | API contract §4.2 documents `show_urgent_message`, `show_urgent_message_and_retry`, `answer_clarification`, and `continue`. `engine_unavailable` must not map to `no_match`; it uses urgent guidance. | Exact enum class name is present in the existing stub as `NextAction`; Python member naming and serialization details: **NEEDS AGREEMENT**. |

The API contract names `EvaluationStatus` and `Checkpoint` in §4.1. Their enum definitions, member sets, and serialization must reflect the safety package/API contract without adding or changing clinical behavior; any unclear values are **NEEDS AGREEMENT**. Lowercase checkpoint representation is required by the named test.

### 3.2 Guidance and model contracts

| Type | Source-supported fields or behavior | Unresolved details |
|---|---|---|
| Guidance block | API contract §4.3 lists `userMessage`, `language`, `recommendedNextStep`, `urgency`, `confidence`, `uncertainty`, `missingInformation`, `sources`, `modelRuns`, `explanation`, `doctorSummaryAvailable`, and `disclaimer`. It expressly excludes diagnosis, medication, treatment plan, disease probability, model class label, and raw model output. | Python field types, nested frozen types, nullability, and exact enum class names: **NEEDS AGREEMENT**. |
| Guidance enum values | The API contract draft lists `recommendedNextStep`, `urgency`, and `confidence` values in §4.3; it also documents `explanation.generatedBy` as `gemini` or `template`. Member 1 assignment B3.5 requires `same_day_clinician_review` and `confidence: low` while D1 is unset. | These are draft values, not clinical approval. No mapping, threshold, new value, or user-facing clinical wording is approved by this SCR. CLIN/PROD decisions and any unset mapping remain pending; exact type names are **NEEDS AGREEMENT**. |
| `ModelRun` | API contract §§4.3, 6.4, and 9.2 show `modelId`, `modelVersion`, `outcome`, and where applicable `fallbackAction` and `reason`. Outcomes documented include `fallback`, `shadow`, and `used`; raw output is not exposed to users. | Exact field set, types, enum class name, reason-code set, and whether fields may be absent or null: **NEEDS AGREEMENT**. |
| `ModelOutput` | API contract §9.3 names `ModelOutput` as the postprocessed return type of `ModelPlugin.postprocess`; output must not expose class labels to users. | No shape or fields are specified. Its contents and validation are **NEEDS AGREEMENT** with Member 2; do not create an inferred prediction schema. |

No model execution, promotion, clinical mapping, threshold, or inference behavior is authorized by this SCR.

### 3.3 Agent, state, and fact contracts

| Type | Source-supported fields or behavior | Unresolved details |
|---|---|---|
| `AgentRequest` | API contract §9.1 shows `requestId`, `caseId`, `agent`, `checkpoint`, `inputs`, `pathwayHint`, `language`, `allowExternalModels`, `agentState`, `userContext`, and `history`. Agents receive only registry-required inputs, never the case object or another agent's state; context/history follow the consent and per-case rules in §§5.9 and 9.1. | Exact Python types, required/optional fields, nested schemas, and whether `requestId` uses an assessment ID or a separate ID: **NEEDS AGREEMENT**. |
| `AgentResult` | API contract §9.2 shows `requestId`, `agent`, `status`, `modelRuns`, `signals`, `missingInformation`, `uncertainty`, `fallbackApplied`, `sources`, `newState`, and `contextProposals`. It documents `completed`, `fallback`, and `failed`; results from a blocked or `service_error` step do not save state or proposals. | Exact types, status enum name, error representation, and nested shapes: **NEEDS AGREEMENT**. |
| `AgentState` | API contract §§5.9, 9.2, and 9.4 document state scoped to an agent and case, `stateVersion`, schema validation, and optimistic locking. | Exact dataclass fields, absent/empty-state representation, schema type, and immutable representation of nested state: **NEEDS AGREEMENT**. |
| `Fact` / `FactProposal` | API contract §5.9 documents fact identifiers, kind/key/value/status, source, confirmation/proposal metadata, and the rule that agents propose facts while the user confirms them. Proposed facts are never passed as confirmed facts. | Exact fields, allowed unions and enum type names, nullability, and source representation: **NEEDS AGREEMENT**. No new fact kinds or clinical interpretation are in scope. |
| `CaseSummary` | API contract §5.9 shows `caseId`, `closedAt`, `text`, and `generatedBy`; case summaries are template-derived from guidance shown to the user and contain no model output. | Exact types, nullability, and whether this type belongs in this Phase 0.5 handoff or a later context interface: **NEEDS AGREEMENT**. |

### 3.4 Opaque IDs

The generator must support these exact required prefixes from Member 1 assignment §10:

`case_`, `turn_`, `rpt_`, `img_`, `asm_`, `sum_`, `usr_`, `ev_`.

IDs are opaque and non-sequential (API contract §2 and the required test). Unspecified ID body format, generator API, collision handling, deterministic/test injection behavior, and whether IDs are represented by distinct wrapper types are **NEEDS AGREEMENT**. Do not introduce numeric counters or claim additional guarantees.

The API contract also uses `msg_`, `fact_`, and `req_` in examples, and the current `ids.py` stub mentions `msg_` and `fact_`. The Member 1 Phase 0.5 assignment explicitly requires the eight prefixes above. Whether the generator also owns those additional identifiers is **NEEDS AGREEMENT**; they are not silently added to this SCR's acceptance criteria.

## 4. Guidance-only and safety constraints

This schema work preserves the guidance-only MVP:

- No diagnosis, prescription, medication name/dose/change, treatment plan, disease probability, model class label, or model-quoted evidence may be represented as user-facing guidance.
- No clinical threshold, mapping, or message wording is created or approved here. Draft API values remain draft pending the designated approvals.
- A safety outcome is never an HTTP error. `matched`, `needs_clarification`, and `engine_unavailable` remain HTTP 200 outcomes with the message; `engine_unavailable` is never `no_match`.
- Any value or behavior not supported by the assignment or API contract is **NEEDS AGREEMENT**, not an implementation default.

## 5. Acceptance criteria and review evidence

The shared change may proceed only after this proposal is reviewed and approved under §7. Implementation acceptance requires all of the following:

1. The changed-file list matches the approved SCR; no Protocol, `safety/`, `model_check/`, or unrelated path is included.
2. Dataclasses are frozen and enums use `str`-`Enum`; fields and behavior trace to the assignment or API contract. No unsupported field, clinical value, threshold, or mapping is added.
3. All eight required ID prefixes are supported and IDs are opaque and non-sequential. Any extra prefixes are excluded unless separately agreed.
4. The four named tests in §6 exist and assert the documented behaviors without weakening, skipping, or deleting tests.
5. Evidence includes the RED output for each behavior before implementation, GREEN output after implementation, and full-suite output after GREEN and REFACTOR as required by `Agent.md` LAW-TDD-001–010. Include the gold-set result and ownership-guard result; if a required guard is still a stub or fails, report that plainly and do not call the gate passed.
6. The PR contains the exact diff and `git diff --stat`; contract consumers review the resulting shapes. Both teams merge the same approved shared commit rather than copying files by hand.

This proposal does not claim that any acceptance criterion has been tested or passed.

## 6. Required Phase 0.5 test names

Member 1 assignment §10 requires these exact test names:

| Exact test name | Required evidence |
|---|---|
| `test_safety_block_has_lowercase_checkpoint` | Demonstrate that the checkpoint representation in the safety block is lowercase; exact checkpoint domain remains subject to agreement. |
| `test_engine_unavailable_next_action_is_show_urgent_message_and_retry` | Demonstrate the documented next action for `engine_unavailable`, without mapping it to `no_match`. |
| `test_guidance_type_has_no_field_for_probability_or_class_label` | Demonstrate the guidance type exposes neither a disease probability field nor a model class-label field. |
| `test_ids_are_prefixed_and_not_sequential` | Demonstrate required-prefix IDs are opaque/prefixed and not sequential; any further generator guarantees remain subject to agreement. |

The proposed test module is listed in §2 only as a candidate location. Test behavior is implemented separately, one behavior per TDD cycle.

## 7. Requirement-to-SCR traceability

| Source requirement | Addressed in this proposal |
|---|---|
| Member 1 assignment §10: Phase 0.5 contract package, safety/turn/next-action/guidance types, ID generator, and four named tests | §§2, 3.1–3.4, and 6 |
| Member 1 assignment §§1 and 10; `Agent.md` Article IV: frozen dataclasses and `str`-Enums | §§2–3 and acceptance criterion 2 in §5 |
| API contract §2: prefixed, opaque, non-sequential IDs | §3.4 |
| API contract §§4.1–4.3 and 5.3: safety block, next action, guidance, and turn response shape | §§3.1–3.2 |
| API contract §§5.9, 9.1, and 9.2: facts, state, agent requests/results, and user-confirmed context | §3.3 |
| API contract §§6.4 and 9.2–9.3: model-run metadata and `ModelOutput` boundary | §3.2 |
| Member 1 assignment §10: 0.6 Protocols and API-boundary errors are separate work | §§1–2 and §8 |
| `OWNERSHIP.toml` and `laws.md` ENG-8.1: contract and test paths are shared-owned; shared changes need an SCR | §§2, 5, and 7 |
| Member 1 assignment §8.1 rules 5–6; `roles.md` rule 7: review rotation, two peer reviews, independent approval | §7 |
| Member 1 assignment §1; API contract safety requirements; `laws.md` ENG-7.1: guidance-only and no invented clinical values | §4 |

## 8. Owners, reviewers, and approvals

| Role | Required action | Status |
|---|---|---|
| Author | Member 1 authors the 0.5 SCR; must not approve or self-review it. | Assigned by Member 1 assignment §§8.1 and 10. |
| Primary Reviewer | Member 3 reviews Member 1's work with evidence under the review rotation. | Assigned; review pending. |
| Peer SCR review | Member 2 also reviews the SCR before it goes to the team leads, per the SCR handoff rule. | Required; review pending. |
| Sentinel | An independent, non-author Sentinel reviews any safety-path impact and records a pass or blocking objection. Whether this contract change requires that pass must be stated by the Sentinel; it is not presumed granted. | Pending; reviewer to be identified. |
| Team leads | Both Team A and Team B leads approve the shared-file SCR before shared paths change. Both teams then merge the same approved commit. | Required prerequisite; both approvals pending. |
| Consumer review | M2/M3 and affected Team A consumers review/accept contract shapes and provider contract tests before integration. | Pending; acceptance is not implied. |

Independent review/approval must come from a human or separate session as required by `roles.md` rule 7. The author cannot approve their own work. Clinical decisions, if any become necessary, go to the documented clinical/product owners; no owner or approval is invented here.

## 9. Out of scope and dependencies

- Phase 0.6 Protocols, including `TurnService`, `CaseStore`, `ContextStore`, `ModelRegistry`, `HealthProvider`, facades, and `ContactsProvider`.
- Shared API error types that the platform maps to `problem+json` (Phase 0.6 per Member 1 assignment §10). The platform mapping implementation is not part of this SCR or assigned to Member 1 by that Phase 0.6 entry.
- Production code, tests, safety rules, model execution, model artifacts, training, inference, commits, pushes, and tags in this preparation task.
- Any changes to `safety/` or `model_check/`.

The Phase 0.5 `ModelRun` and guidance contracts are part of the handoff for Member 2's B2.1 and Member 3's B5.4. Those tasks also depend on the `ModelRegistry` and `HealthProvider` Protocol/interface contracts assigned to Phase 0.6. This Phase 0.5 SCR alone does not unblock B2.1 or B5.4; the Phase 0.5 and 0.6 contracts must be agreed and delivered. No dependent implementation should begin using unapproved shapes.

## 10. Open decisions

1. Resolve the 0.5-versus-0.6 error-type discrepancy between the orchestration interface draft and Member 1 assignment §10 for Phase 0.6. This SCR follows the assignment and excludes errors; the discrepancy alone does not block unrelated Phase 0.5 contract work.
2. Agree exact Python field types, nested types, optionality, and serialization where marked **NEEDS AGREEMENT**.
3. Agree whether `TurnOutcome` and `TurnResult` are separate types.
4. Agree the complete enum class names/member sets and checkpoint domain without adding unsupported clinical behavior.
5. Agree `ModelOutput` contents with Member 2; no prediction shape is inferred here.
6. Agree whether `CaseSummary` belongs in this 0.5 contract handoff or a later context interface.
7. Agree whether `msg_`, `fact_`, and `req_` belong in the 0.5 ID generator, beyond the eight required prefixes.
8. Confirm the proposed test-file path and identify the independent Sentinel reviewer if the safety-path review is required.

Until these decisions are resolved, the affected fields, type names, and behaviors remain **NEEDS AGREEMENT** and must not be silently filled in.
