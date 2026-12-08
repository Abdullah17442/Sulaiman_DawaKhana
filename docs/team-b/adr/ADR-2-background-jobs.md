# ADR-2: Durable assessment jobs and restart behavior

**Status:** PROPOSED - NOT APPROVED.
**Owner:** Member 1.
**Decision scope:** B3.3 assessment workflow and restart behavior.
**References:** [Member 1 assignment](../prompt-m1-gate-workflow.md), sections 10 and 13; [`docs/API_CONTRACT.md`](../../../docs/API_CONTRACT.md) sections 5.7, 9.2, and 9.5; [`MODEL_CONTEXT.md`](../../../MODEL_CONTEXT.md).

## Context and required behavior

An assessment may run in background while new user input arrives. The workflow must re-check the Safety Gate at each guarded step so a late emergency blocks the remaining work. A process restart must never turn missing or incomplete work into a silent `no_match`.

The project is described as a modular monolith with one database. The assignment explicitly asks this ADR to compare asyncio tasks, a durable job table, and a worker queue.

## Options

| Option | Benefits | Risks / unresolved costs |
|---|---|---|
| In-process asyncio task | Few moving parts and no separate queue. | Task state does not survive process loss; recovery and user-visible failure behavior would need another durable mechanism. |
| Durable database job table | Fits the one-database architecture and can retain job/step state across restarts. The assignment suggests an `orchestration_` table prefix. | Requires persistence, locking, replay/idempotency decisions, migration, and recovery tests. These are not implemented. |
| Worker queue | Can support durable scheduling and separate workers. | Adds infrastructure and operational requirements not specified by the current project contract. |

## Proposed decision

**Recommend a durable database job table for review**, with an `orchestration_` prefix, rather than treating an in-memory task as the source of truth. This is a draft recommendation only; no table, dependency, or migration is authorized by this ADR.

## Draft restart and failure behavior

API contract section 5.7 defines assessment-level statuses and their user-visible fields:

- The synchronous gate runs first. A blocked result returns HTTP 200 with `status: blocked`, the safety result, and `nextAction`; nothing downstream runs.
- A `no_match` gate result returns HTTP 202 with `status: running`. The assessment resource reports its current stored status.
- Assessment `failed` means a step with no fallback failed; the response has `guidance: null` and the safety block remains current.
- `service_error` is a step outcome. If a fallback exists, processing may still complete; it is not itself the assessment-level `failed` status.
- New inputs must be seen by remaining checkpoints, which re-evaluate all case inputs.

This ADR does **not** promise automatic replay, resume, or idempotency for an interrupted model invocation. The API contract does not define how to classify a process restart that leaves a step without a recorded outcome, nor whether that model step is safe to rerun. Until those decisions are reviewed, do not claim a recovered step completed or silently convert it to `no_match`. The user-visible restart result for that ambiguous state remains **NEEDS APPROVAL**; no new API status or response field is proposed here.

Any emergency result already determined by the gate must not be hidden by job persistence or audit failure.

**NEEDS APPROVAL:** exact recovery status for an interrupted step, retry/replay policy, locking, idempotency boundaries, and failure-to-HTTP mapping. Member 2's assigned review of model-run behavior on restart is pending; Member 3 is the designated reviewer of Member 1 work, and both are assigned to review the ADR drafts. These reviews are separate from any SCR/team-lead approval. The API contract must govern the final behavior; this draft invents no status code or clinical behavior.

## Approval

The independent reviews and any required Team A interface review remain outstanding. This ADR is not approved and makes no code changes.
