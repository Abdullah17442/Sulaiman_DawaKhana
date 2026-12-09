# Team A and Team B: how the pieces connect

This page describes the agreed hand-off. Look up unfamiliar words in
[`../GLOSSARY.md`](../GLOSSARY.md).

## Current status and app composition

Team A maintains `backend/src/generaldoctor/platform/app.py` and is responsible for
the Phase 0.3 composition root: mount Team A routers now and keep Team B router
inclusions optional until those routers are delivered. Do not edit Team B
implementation files or block Team A work on Team B stubs.

The app factory marks a Team B module as `pending_team_b` when it imports
successfully but does not yet export an `APIRouter` named `router`. If a Team B
module or dependency is missing and blocks startup, isolate that optional
inclusion in Team A's composition root or a Team A-owned placeholder, mark the
hook `# TODO: Team B`, and report it. Do not catch or suppress unrelated import
errors.

## Team A provides

- The app setup and the Team A routers for platform, cases, context, reports,
  imaging, and audit.
- Service injection points on app state: `turn_service`, `contacts_provider`,
  `model_registry`, and `health_providers`. Their final types and behavior depend
  on the agreed shared Protocols.

## Team B integration points

Team A's app factory lists the following Team B modules. Team B owns the
implementation of each module and must not edit `platform/app.py`.

| Team B module | Router module | Expected route area |
|---|---|---|
| Orchestration | `generaldoctor.orchestration.routes` | Case assessments |
| Models | `generaldoctor.models.routes` | Model administration |
| Summary | `generaldoctor.summary.routes` | Clinician summaries |
| Explanation | `generaldoctor.explanation.routes` | No route currently specified |
| Knowledge | `generaldoctor.knowledge.routes` | No route currently specified |

When a route is ready, Team B exports an `APIRouter` named `router` from its
listed `routes.py` module. Define paths without `/api/v1`; Team A's app factory
adds that prefix. Until then, the module may remain pending and does not block
Team A's app startup. Exact integration hooks are the five module paths in the
table above.

Team B also supplies implementations for the app's `turn_service`,
`contacts_provider`, `model_registry`, and `health_providers` slots as their
contracts are approved and implemented. The slots are wiring points, not proof
that a service, interface, or model is approved.

## When something is missing

Shared Protocols and contracts must not change until both team leads and the
required reviewers approve the proposed change. M1/M2 signatures, return types,
and failure behavior that remain pending must not be inferred. For clinical
decisions, model promotion, or safety behavior, keep the feature disabled until
the required independent and clinical approvals are recorded.
