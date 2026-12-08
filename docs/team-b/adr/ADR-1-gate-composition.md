# ADR-1: Gate composition through the TurnService Protocol

**Status:** PROPOSED - NOT APPROVED.
**Owner:** Member 1.
**Decision scope:** Phase 0.5/0.6 and B1 gate composition.
**References:** [Member 1 assignment](../prompt-m1-gate-workflow.md), sections 4 and 10; [`docs/API_CONTRACT.md`](../../../docs/API_CONTRACT.md) sections 1.2 and 9; [`OWNERSHIP.toml`](../../../OWNERSHIP.toml).

## Context

The safety gate must be called by orchestration, while the message route and case storage belong to Team A. Importing orchestration directly from Team A case modules would create a dependency cycle and violate the module boundary.

Member 1 assignment section 4, O3, is the governing interpretation of API contract section 1.2: orchestration depends on the other modules' Protocols in `contracts/`, not on their implementation modules. Boundary tests must enforce this rule; the diagram is not authorization for implementation imports.

## Proposed decision

1. Team A routes call the shared `TurnService` Protocol in `contracts/protocols/`.
2. Team A's composition root (`platform/app.py`, Team A-owned) injects Member 1's real `TurnService` implementation.
3. Orchestration calls Team A services only through the agreed Protocols in `contracts/protocols/` (`CaseStore`, `ContextStore`, `ReportsFacade`, `ImagingFacade`, and `AuditFacade` as needed).
4. Only orchestration sequences the Safety Gate and downstream models/search/LLM for user guidance.
5. Tests use contract-tested fakes until the real provider implementation is integrated.

This follows the assignment's proposed ADR-1 and API-contract boundary language. It does not authorize edits to `platform/app.py`, `contracts/`, or any other shared path.

## Consequences

- The shared `TurnService` contract must be agreed before Team A or Team B integrates the real implementation.
- Team A owns the composition root; Member 1 must not edit it.
- The protocols and types are shared-owned and need separate Phase 0.5/0.6 SCRs.
- Boundary tests must enforce that Team A modules do not import orchestration internals.

## Approval and unresolved items

**Reviews and approvals pending:** Member 2 and Member 3 are assigned to review the ADR drafts; the review rotation designates Member 3 as reviewer of Member 1 work. Team A must accept the `TurnService` interface and composition-root handoff through interface review/contract tests. These reviews are distinct from the Phase 0.5/0.6 SCR approval, which requires both team leads. The API contract remains a draft pending ENG/PROD sign-off; this ADR does not claim that sign-off.

No code or shared contract has been changed by this draft.
