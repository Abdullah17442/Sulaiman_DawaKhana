# Phase 0.1-0.4 Sentinel review

**Status:** findings prepared from repository evidence. This is not a Sentinel approval or a claim that Phase 0 is complete.
**Reviewer role:** Member 2 (advisory in this session).
**Review date:** 2026-12-08.
**Source assignment:** [Member 2 assignment](./prompt-m2-models.md), section 10.

## Scope and evidence

The assignment asks for a Sentinel review of Team A's Phase 0.1-0.4 work, including whether the ownership guard can be bypassed, whether the safety engine remains independent, and whether the model folder and `mdl_` naming match the skeleton.

This review is read-only. No model artifact was opened, loaded, deserialized, executed, hashed, or trained.

## Recorded validation evidence

These are results recorded during the earlier repository audit; they were not rerun for this documentation review.

| Command | Recorded result | What it establishes |
|---|---|---|
| `cd backend; python -m pytest -q` | `399 passed in 12.01s` | Backend test baseline only. It includes `backend/tests/emergency/test_independence.py`; it does not establish that the ownership guard works. |
| `python scripts/check_ownership.py` | Exit code `0`; the script is a stub and performs no ownership check. | **Not a guard pass.** |
| Gold validation | `100` cases; `passed: true`; `0` false negatives; one false positive (`GSS-0096`); `100` unreviewed items. | Prior recorded gold-set result. The exact invocation was not retained in the audit record, so it is not reconstructed here. |

The negative cross-team test PR was **not attempted**. The preparation task was read-only, and the ownership script is a stub that cannot enforce or meaningfully test rejection of an out-of-team path.

## Findings

| Phase | Observed state | Finding |
|---|---|---|
| 0.1 - ownership guard | [`scripts/check_ownership.py`](../../scripts/check_ownership.py) contains only its module docstring and `from __future__ import annotations`. Running it returned exit code 0 without checking paths. | **BLOCKED / NOT VERIFIED.** A negative ownership test cannot establish that the guard rejects an out-of-team change while the guard is a stub. Do not treat the zero exit code as a pass. |
| 0.2 - packaging | [`backend/pyproject.toml`](../../backend/pyproject.toml) has `dev` and `llm` extras, but no dynamic `team-a` or `team-b` extras. [`backend/requirements/team-b.txt`](../../backend/requirements/team-b.txt) contains comments only. | **INCOMPLETE.** The planned team-extra packaging is not present. `pyproject.toml` is shared-owned and is not changed by this review. |
| 0.3 - module skeleton | Team A and Team B package paths exist. The audited Team B orchestration, contracts, and model implementation files are marked `Structure only. No implementation yet.` | **SCAFFOLD PRESENT; IMPLEMENTATION NOT PRESENT.** This is consistent with a skeleton, not evidence that module behavior is complete. |
| 0.4 - persistence skeleton | [`backend/src/generaldoctor/platform/persistence.py`](../../backend/src/generaldoctor/platform/persistence.py) and [`backend/migrations/env.py`](../../backend/migrations/env.py) are stubs. Migration module directories contain `.gitkeep` files and no version migrations. | **SCAFFOLD PRESENT; PERSISTENCE NOT VERIFIED.** No database migration exists to verify table naming. |

## Assigned Sentinel checks

1. **Can the ownership guard be bypassed?** The required negative test PR was not attempted for the reasons above. The guard is a stub, so bypass resistance remains unverified. This is the blocking finding.
2. **Does safety remain independent of model/network packages?** The backend suite reported `399 passed`; it includes [`backend/tests/emergency/test_independence.py`](../../backend/tests/emergency/test_independence.py), which verifies safety imports stay within the standard library/safety package, rejects network/process imports, and exercises disabled networking and unavailable model/LLM/RAG/OCR packages. No safety files were changed.
3. **Do `models/` and `mdl_` naming match the skeleton?** The top-level `models/` layout and `backend/migrations/models/` directory exist. The latter has no migrations, so `mdl_` table-prefix usage cannot yet be verified.

## Signal and approval status

**Open Sentinel Objection (advisory):** Phase 0.1 cannot be approved because the ownership guard does not enforce the ownership map. A change to a shared or other-team path could pass without detection, undermining the ownership and shared-change gates.

No Sentinel Approval is issued. A human or independent reviewer must review the implemented guard and its negative tests before this finding is closed. The Phase 0.2-0.4 findings above also remain open for their assigned owners.
