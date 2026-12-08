# Models interface (draft)

**Status:** PROPOSED INTERFACE DRAFT - needs agreement from consumers and alignment with the proposed Protocols in `contracts/protocols/`, which remain stubs pending Phase 0.5/0.6 approval.
**Owner:** Member 2.
**Scope:** Member 2's `models/` facade, model plugins, and their handoff to orchestration.
**References:** [Member 2 assignment](../prompt-m2-models.md), [`docs/API_CONTRACT.md`](../../API_CONTRACT.md) sections 6.1-6.5 and 9.3, [`models/model.md`](../../../models/model.md).

## Boundary

- `models/` imports `contracts/` only; it must not import `cases/` or `orchestration/`.
- Other Team B modules call the models facade (`backend/src/generaldoctor/models/api.py`), not model package internals.
- Member 2 provides the model-registry behavior; Member 1 provides the shared `ModelRun`, `ModelRegistry`, and `HealthProvider` contract shapes through Phase 0.5/0.6.
- The actual `contracts/` and model implementation files are currently structure-only. This draft does not define or approve those shared shapes.

## Proposed facade operations

| Operation | Draft contract | Status |
|---|---|---|
| `input_schema(input_type)` | Return the JSON Schema for a registered input type. Exact Python argument/return types and unknown-type failure are **PENDING**; the assignment does not define them. | Pending contract/interface sync |
| Registered input types | Expose the registered `inputType` names. Whether this is a property or callable, and its exact return type, are **PENDING**. | Pending contract/interface sync |
| `run(input_type, inputs, *, pathway_hint)` | Return `tuple[ModelRun, ...]`, as API contract section 9.3 specifies. Exact parameter annotations and `ModelRun` fields depend on the shared contract. | Return shape recorded; shared type remains a stub |
| `health()` | Report registry health through the shared `HealthProvider` Protocol. Result type/fields and failure semantics are **PENDING**. | Pending contract/interface sync |
| Image shadow hook | Assignment requires an image shadow hook. Exact function name, parameters, return type, and failure behavior are **PENDING**. | Pending interface sync |

## Required outcome behavior

The following behaviors and reason codes are from API contract section 6.4; they are not implemented here:

- No model registered for the input: agent fallback, `fallback` with reason `no_model_registered`.
- `development`: not run and not listed.
- `staging`: run in `shadow`; store for evaluation only, never show to users or use for guidance; admins may view shadow output.
- `production` with recorded approval: postprocess to an approved `risk_signal`, outcome `used`.
- `production` without approval: refuse at load; `fallback` with reason `not_approved_for_production`.
- `disabled` or `unavailable`: `fallback` with reason `model_disabled` or `model_unavailable`.
- Below `confidenceThreshold`: `fallback` with reason `low_confidence`.
- Inference error or timeout: step outcome `service_error`, then `fallback` with reason `model_error`.
- `confidenceThreshold: null`: shadow only. Current documentation says no model is approved and every threshold is null.
- A model API cannot promote a model. Disable/kill-switch behavior and reload safety require tests before implementation is considered complete.

The exact `ModelRun` fields remain governed by the shared contract and must be agreed before code.

## Plugin Protocol from API contract 9.3

The following is the existing documented plugin boundary, reproduced from [`docs/API_CONTRACT.md`](../../API_CONTRACT.md), section 9.3. It is not implemented by this draft:

```python
class ModelPlugin(Protocol):
    manifest: ModelManifest
    def validate_input(self, data: Mapping[str, Any]) -> None: ...  # raises InvalidModelInput
    def preprocess(self, data: Mapping[str, Any]) -> Any: ...
    def predict(self, processed: Any) -> Any: ...
    def postprocess(self, raw: Any) -> ModelOutput: ...
    def validate_output(self, out: ModelOutput) -> None: ...
```

`preprocess` includes unit conversion and `featureMap`. `postprocess` must not expose class labels to users. These details do not supply a clinical feature mapping, threshold, or approval.

## Validation and artifact safety

- Validate inputs using the registered JSON Schema at the boundary.
- Check the manifest SHA-256 before any artifact load; a mismatch must result in `unavailable`.
- Do not load any `.joblib` or `.pt` artifact from the current repository until its hash and trusted provenance are verified.
- No production approval, confidence threshold, feature mapping, or clinical interpretation is supplied by this draft.

## Fakes, tests, and handoffs

- Until the real facade lands, orchestration tests use a fake implementing the agreed facade and shared Protocol.
- Member 1 needs `input_schema`, `run`, `health`, and the shadow hook for B3.3/health integration; the B2.5 facade is the planned handoff.
- Member 2 needs the Phase 0.5/0.6 shared types and Protocols from Member 1 before B2.1 can reach GREEN.
- The provider must supply contract tests that pass against both the fake and real facade.
- Required behavior tests are listed in [Member 2 assignment](../prompt-m2-models.md), section 13. No such model behavior tests are currently present.

No concrete fake-return example is specified here: exact `ModelRun` construction and the health/shadow return shapes depend on the pending shared Protocols. Fakes must implement the agreed interface; concrete examples remain **PENDING** rather than invented.

## B2.6 admin operations

The API contract section 6.5 defines these operations for roles `model_admin` and `clinical_reviewer`. The registry API can disable models but cannot promote them; enabling, promotion, and rollback go through a registry PR and CI.

| Operation | Contract path | Draft behavior |
|---|---|---|
| List | `GET /api/v1/admin/models` | List entries with version, status, and approval |
| Show | `GET /api/v1/admin/models/{modelId}` | Show versions, manifest, metrics, and hash check |
| Disable | `POST /api/v1/admin/models/{modelId}/disable` | Audited kill switch; fallback takes effect at once |
| Shadow results | `GET /api/v1/admin/models/{modelId}/shadow-results` | Return de-identified shadow outputs for evaluation |
| Evaluate | `POST /api/v1/admin/models/{modelId}/evaluate` | Run suite and gold cases in staging; returns `202` and report ID |
| Reload | `POST /api/v1/admin/registry/reload` | Reload after CI deploy; reload safety while requests run must be tested |

## Approval

**No approval is recorded.** Member 1 and Member 3 must read and accept this Team B interface under the interface-sync rule; Member 1 is the assigned reviewer for Member 2 work. Team A's consumption remains subject to the agreed Protocol and provider contract test. Any shared contract change remains an SCR requiring both team leads' approval.
