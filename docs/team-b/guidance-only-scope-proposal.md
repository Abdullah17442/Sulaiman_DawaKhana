# Guidance-only MVP scope alignment proposal

**Status: PROPOSED — NOT APPROVED**

This proposal responds to the product direction “guidance only.” It does not amend either
Member 1 or Member 2's assignment, the MVP PRD, or the API contract. All deferrals below are
proposals to change sequencing or MVP scope; the original requirements remain recorded.

## 1. Sources and interpretation

This proposal uses the original [Member 1 assignment](./prompt-m1-gate-workflow.md),
[Member 2 assignment](./prompt-m2-models.md), [MVP PRD v1.1](./GeneralDoctor_AI_New_MVP_PRD_v1_1.pdf),
[API contract](../API_CONTRACT.md), [Agent.md](../../Agent.md), [laws.md](../../laws.md),
[roles.md](../../roles.md), [Signals.md](../../Signals.md), and
[OWNERSHIP.toml](../../OWNERSHIP.toml), together with the six current preparation documents:
[Sentinel review](./phase-0-sentinel-review.md), [model inventory](./model-inventory.md),
[models interface](./interfaces/models.md), [ADR-1](./adr/ADR-1-gate-composition.md),
[ADR-2](./adr/ADR-2-background-jobs.md), and
[orchestration interface](./interfaces/orchestration.md).

For planning only, this proposal takes the conservative interpretation that the guidance-only
MVP will not execute disease-model inference at runtime, including shadow inference. It will
not load model artifacts or train models. Whether the product direction intends to prohibit
shadow-only evaluation as well as user-facing model outputs is a product decision, not an
assumption that this proposal can settle.

The PRD already prohibits disease diagnosis, diagnosis from X-ray/CT/blood-smear images, and
medicine prescription or change. The proposed scope therefore narrows implementation, rather
than relaxing those existing safety requirements.

## 2. Proposed allowed MVP functionality

Subject to the approvals in §8, “guidance only” may include:

- Symptom intake, clarification, and user correction of information, without classifying the
  user as having a disease.
- Emergency-sign screening through the existing safety gate. Emergency outcomes remain
  fail-closed and user-visible; `matched`, `needs_clarification`, and `engine_unavailable`
  remain normal HTTP 200 safety responses. The gate re-evaluates all case inputs at each
  checkpoint, and downstream work cannot delay or hide urgent guidance.
- Faithful extraction and organization of user-provided report content, values, units, image
  type, and image quality. Ask the user to confirm extracted report fields before relying on
  them. Do not infer a disease from an image or a single lab value.
- Plain-language explanation of confirmed report content and symptoms using approved
  knowledge sources and templates, with uncertainty, missing information, and sources shown
  where available. Do not add a conclusion unsupported by the supplied evidence or an
  approved source.
- Non-diagnostic next-step guidance, such as clinician review, using only existing approved
  rules and the explicitly specified safe default while D1 is unset:
  `same_day_clinician_review`, `confidence: low`. No new mapping or threshold is proposed.
- A doctor-ready summary of user statements, confirmed report fields and units, safety
  outcomes/messages, guidance already shown, missing information, and questions for the
  clinician. Preserve the PRD's requirement to put urgent guidance first when applicable.
- User feedback and appropriate audit records, subject to the existing ownership, consent,
  privacy, and urgent-guidance requirements.

The PRD asks for medicine names to be extracted from uploaded documents and current medicines
to appear in a doctor summary. This proposal permits only faithful extraction/display of
user-supplied information with confirmation; it does not permit recommending, starting,
stopping, changing, or prescribing a medicine. Whether even this limited handling is intended
by the product manager remains a question for approval.

## 3. Prohibited functionality

The proposed MVP must not:

- Diagnose, rule in, or rule out diabetes, lung cancer, dengue, malaria, COVID-19, pneumonia,
  or another disease.
- Diagnose from X-ray, CT, blood-smear images, a single lab value, or a model output.
- Prescribe medicine, recommend a medicine or dose, recommend a medication change, or provide
  a treatment plan.
- Show disease probabilities, model class labels, raw model output, or model-quoted evidence
  to users.
- Infer a clinical threshold, unit-plausibility cutoff, feature mapping, risk mapping, or
  clinical message that has not been supplied and approved by its authorized owner.
- Execute an unapproved model, load or deserialize any model artifact, promote a model through
  an API, or train a model.
- Send user data to an external model while external processing is off or without the required
  case consent and product data-policy approval.
- Change `safety/` or `model_check/` outside their custodian/SCR process.

Model registry promotion, when model work is later approved, remains PR/CI-only; registry
operations cannot promote models.

## 4. Member 1 requirements retained for guidance

The following Member 1 responsibilities remain necessary; this proposal does not delete or
reassign them:

| Assignment requirement | Guidance-only reason / proposed treatment |
|---|---|
| Phase 0.5 contracts and 0.6 Protocols, including `TurnService`, `CaseStore`, `ContextStore`, `ModelRegistry`, `HealthProvider`, report/image/audit facades, `ContactsProvider`, IDs, and boundary errors | Retain as shared integration foundations. Submit shared-file changes through SCRs and obtain both team leads' approval. Protocols remain under `contracts/protocols/`. |
| ADR-1 and ADR-2 | Retain as proposals. ADR-1's Protocol-only dependency and Team A composition-root handoff apply. ADR-2 restart/failure behavior still needs the required reviews and approvals. |
| B1.1–B1.3 and B1.5 | Retain: gate all case inputs, fail closed, preserve HTTP 200 safety outcomes, handle consent/external processing, and enforce module boundaries. Second opinion remains rules-only while external processing is off. |
| B1.4 interface handoff | Retain Member 3's intake-follow-up ownership; M1 consumes the agreed facade through its interface. |
| B3.1–B3.5 | Retain registry/agent infrastructure, privacy-limited requests, gate-first workflow, guarded downstream steps, state/proposal saving rules, and the specified D1 safe default. Model-dependent work must not be interpreted as permission to execute models. |
| M1-owned B3.6 safety, navigation, and audit agents | Retain where needed for the guidance workflow, with no invented mappings and with fallback behavior while clinical values remain unset. |
| Frozen safety and model-check custody; TDD, ownership, reviews, and SCR requirements | Retain unchanged. This proposal authorizes no change to safety paths or shared files. |

For B3.3, the proposed workflow may contain only the non-model guidance steps. The synchronous
gate and `SafetyGate.run_guarded` requirements still apply to downstream steps. How an
assessment represents an omitted model step versus the API contract's `no_model_registered`
fallback and `modelRuns` fields must be agreed before implementation; this proposal does not
invent a response shape or status.

## 5. Member 2 requirements retained without active disease models

| Member 2 responsibility | Proposed treatment in a no-active-model MVP |
|---|---|
| Phase 0 Sentinel review of 0.1–0.4 | Retain. It is not complete: the negative ownership test PR was not attempted and the ownership guard is a stub. No Sentinel approval is claimed. |
| Read-only inventory and `.pt` discrepancy | Retain. Preserve the metadata-only record and resolve the four-file provenance discrepancy using trusted documentation before any future artifact use. Do not load or hash artifacts as part of this proposal. |
| Models interface and `ModelRun`/`ModelRegistry`/`HealthProvider` handoff | Retain the interface-sync obligation and M1/M2 dependency. If the agreed API requires it, a no-model state may use the contract's existing `no_model_registered` fallback; agree the exact call and response contract first. |
| B3.6 `report_extraction` | Retain for report extraction of confirmed fields and units, without diagnosis or unsupported interpretation. |
| B3.6 `vision_quality` | Retain for image usability/quality only; it must not judge disease content. |
| B3.6 `lab_interpretation` | Retain only a contract-compatible fallback path if required by the agreed workflow. No disease-model inference or clinical interpretation without an approved source/rule. |
| B2.1 manifest/hash safeguards | Defer model loading and registry activation. Preserve the hash-before-load and provenance requirements as hard prerequisites to any later model execution. |
| B2.2 input schemas | Retain boundary validation required for any structured input. Defer model-specific registered-input schemas unless the approved guidance workflow depends on them; do not make a schema a clinical interpretation rule. |
| B2.3 unit conversion | Preserve source values and units for report fidelity. Defer model-training-unit conversion and any “probably wrong” detection rule until its criteria and handling are approved. Do not silently convert or invent cutoffs. |
| B2.4 model wrappers; B2.5 active runs and shadow outputs | Defer all ten model wrappers and runtime inference, including shadow inference, under this proposal. Keep all original requirements recorded for later approval; do not delete legacy folders or model files. |
| B2.6 model administration | Defer registry-specific list/show/disable/shadow-results/evaluate/reload routes while no model is active. The no-promotion rule remains. Before any future model can run, the required kill-switch, audit, and safe-reload behavior must be implemented and tested. The PRD's basic admin review capability is not thereby removed. |
| Remaining B3.6 `imaging_finding` and `multimodal_fusion` | Defer their model-dependent behavior. The original requirements remain listed for a later approved model phase. |
| Registry specification, conversion report, evaluation-pack template, conversion table/tests | Defer the model research/evaluation deliverables with active model work. No training or conversion experiment is authorized here. |

The no-active-model interpretation is stricter than “no model output reaches the user”: it
also excludes inference whose output is hidden in shadow storage. The product manager and both
team leads must explicitly accept or reject that interpretation.

## 6. Original requirements proposed for deferral (not deletion)

The following original assignment items are proposed for a later, separately approved model
phase:

- M2 B2.1–B2.6 model activation work: manifests tied to executable artifacts, registered
  model-input schemas, model-specific feature/unit conversion, wrapping the ten models,
  runtime and shadow inference, and model administration.
- M2 model-facing agent behavior that consumes or combines model outputs: model-backed
  `lab_interpretation`, `imaging_finding`, and `multimodal_fusion`.
- Model conversion/equivalence research, calibration and subgroup evaluation materials, and
  threshold evidence preparation. CLIN retains threshold/mapping authority.
- The model-run/restart review for ADR-2 until its model-run assumptions can be assessed.

These are deferrals only. They remain requirements in the original [Member 2 assignment](./prompt-m2-models.md)
and must be tracked as such. Any later activation requires an explicit scope decision, trusted
provenance, approved interfaces and policies, required tests/reviews, and all applicable
clinical approvals. Nothing here authorizes diagnosis.

## 7. Existing blockers by type

### Engineering and governance

- The ownership guard is a stub; the required negative cross-team test PR is unattempted.
  Phase 0.1 and the Sentinel finding therefore remain blocked.
- Phase 0.5/0.6 shared contracts and Protocols need SCRs and both team leads' approval.
  Member 2's B2.1 depends on these handoffs.
- Phase 0.7/0.8 work belongs to Member 3. The baseline must not be declared complete until
  required Phase 0 checks pass.
- M2's B3.6 agent work depends on M1's B3.1 agent base, loader, and registry entries. M1's
  B3.3 integration depends on the M2 facade and Member 3's knowledge/explanation handoffs.
- Interface acceptance/review remains pending for the models and orchestration sheets; the
  ADR reviews and Sentinel sign-off also remain outstanding under their respective assignments.
  The [orchestration interface](./interfaces/orchestration.md) needs its “approved API
  contract” / “approved error types” wording corrected; its Phase 0.5 section should enumerate
  the assignment's exact ID prefixes and frozen dataclass/`str`-Enum requirements, and B1.5
  should state the actual boundary-test requirements.
- Summary route/module ownership remains a handoff to resolve under `OWNERSHIP.toml` and
  Member 3's B6 work.
- The API contract remains a draft pending ENG/PROD sign-off. Consent and external-processing
  requirements remain in force; external processing stays off until the required product
  approval.
- Model tests and research deliverables are not completed by the preparation documents.

### Clinical and model-governance

- No model currently has a production approval and thresholds remain null in the API contract.
- The four `.pt` files conflict with the catalogue's statement that image weights are absent;
  identity, provenance, licensing, and permissible use remain unresolved.
- The dengue unit mismatch is documented, but no approved detection criteria or plausibility
  limits exist. Malaria's near-target features, pneumonia's unavailable hospital measurements,
  and COVID-19's undecided features remain unresolved model limitations.
- Clinical thresholds, feature mappings, `recommendedNextStep`/urgency mappings, and clinical
  wording require the designated clinical owner; none is proposed here.
- Whether report content may include faithful medication extraction/display in a
  guidance-only product requires product clarification; no medication advice is allowed.

## 8. Conflicts and decisions requiring approval

| Decision / apparent conflict | Required decision or approval |
|---|---|
| Does “guidance only” prohibit all runtime disease-model inference, including shadow inference, or only user-facing diagnosis/model output? The PRD prohibits diagnosis but includes six disease pathways and AI agents; the API contract describes shadow and production model states. | Product manager sets the product scope; both team leads approve assignment sequencing/deferrals. |
| May the MVP faithfully extract and display user-supplied medication names/current medicines without recommending changes? PRD §§6.2 and 6.6 request this content; the product direction prohibits prescriptions/changes. | Product manager clarifies the boundary; clinical/privacy owners review as applicable. |
| How are assessments represented when no model step runs: omitted step, or `no_model_registered` fallback and `modelRuns` entry? What does `health()` report for an inactive registry? | M1/M2 interface sync; API-contract owners and both team leads approve any shared-contract change by SCR. |
| The API contract's model/admin behavior, including shadow inference, may exceed the proposed runtime scope. | Product manager and both team leads approve a deferral; ENG/PROD sign off the API contract. |
| Clinical thresholds, unit plausibility, model feature mappings, output/risk mappings, and user-facing clinical messages are unset or unapproved. | CLIN/data owner decides clinical values and wording. Engineering must not substitute values. |
| External processing and Gemini explanation are off by default pending consent and product data-policy approval. | PROD approves the data policy; the user-consent boundary remains required. |
| The orchestration-interface approval language and missing contract details noted in §7. | Correct the draft and complete required independent interface reviews before implementation. |
| Ownership guard and shared-file process are not yet enforceable/complete. | Team A completes the owned Phase 0.1–0.4 work; SCRs and shared-file approvals follow the project process. |

No approval is recorded by this proposal. `PROPOSED`, `NEEDS APPROVAL`, and `DEFERRED` are
planning labels only; they do not amend the original assignments or authorize implementation.

## 9. Proposed dependency-aware sequence

1. **Approve or reject this scope interpretation.** Product manager decides the model-inference
   boundary and medication-data question. Both team leads agree which original tasks are
   retained for the MVP versus deferred. Record the decision without deleting assignment items.
2. **Close Phase 0 governance blockers.** Team A owns 0.1–0.4; Member 1 authors the 0.5/0.6
   shared-contract SCRs; Member 3 owns 0.7/0.8. M2's Sentinel review remains advisory and
   cannot pass until the ownership guard and required negative test evidence exist. Do not move
   `v0-baseline`.
3. **Approve and synchronize shared contracts/interfaces.** Complete both team leads' SCR
   approvals and consumer/provider interface reviews. Resolve the orchestration draft issues
   listed in §7, including ID prefixes, data-type constraints, boundary-test scope, and
   non-approved API/error wording.
4. **Implement M1 guidance safety core in assigned order.** After the applicable gates pass,
   do B1.1, B1.2, B1.3, and B1.5 test-first. Keep B1.4 with Member 3. Preserve fail-closed
   HTTP 200 safety behavior and consent boundaries.
5. **Build M1 workflow prerequisites.** Complete B3.1, then B3.2–B3.5 and M1-owned B3.6.
   B3.3 retains the synchronous gate and guarded downstream steps; agree explicitly how the
   no-model workflow is represented before coding it.
6. **Implement only M2 guidance-critical non-model work.** After M1's B3.1, the Team A
   `ReportsFacade` (A5) and `ImagingFacade` (A6), and the relevant interface handoffs, prioritize
   `report_extraction` and `vision_quality`, plus a contract-compatible no-model/fallback path
   only if the approved workflow requires it. Do not execute or load models. Keep unit values
   faithful and unresolved clinical interpretation out of scope.
7. **Integrate approved knowledge, templates, summaries, and admin review.** Coordinate with
   Member 3's knowledge/explanation/summary facades and confirm summary-route ownership.
   External model processing remains off until consent and PROD data-policy approval.
8. **Re-open deferred M2 model tasks only by a new decision.** Before any model execution,
   resolve provenance/licensing, obtain relevant clinical/product approvals, complete the
   manifest/hash and kill-switch safeguards, and pass required tests and independent reviews.
   Promotion remains through PR/CI only, never through an API.

## 10. Approval checklist and preserved assignment record

Required before this proposed scope can be treated as the MVP plan:

- Product manager: approve the meaning of “guidance only,” runtime/shadow inference exclusion,
  and the medication-data boundary.
- Both team leads: approve the retained/deferred assignment map and any SCRs for shared
  contracts, Protocols, or API changes.
- ENG/PROD: sign off the API contract and external-processing data policy as applicable.
- CLIN/data owner: supply or reject clinical thresholds, mappings, unit rules, and wording
  before any such behavior is implemented.
- Interface consumers/providers and designated independent reviewers: accept the revised
  interfaces and review evidence in their assigned lanes. No author self-approval.

The original [Member 1 assignment](./prompt-m1-gate-workflow.md) and
[Member 2 assignment](./prompt-m2-models.md) remain authoritative until these approvals are
recorded. This proposal records a possible scope and order; it deletes, completes, or waives no
original requirement.
