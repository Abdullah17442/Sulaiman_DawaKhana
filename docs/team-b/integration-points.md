# Team B and Team A: how the pieces connect

This page describes the agreed hand-off. Look up unfamiliar words in
[`../GLOSSARY.md`](../GLOSSARY.md).

## Route hand-off

Team A maintains `backend/src/generaldoctor/platform/app.py` and the app's
router composition. Team B maintains implementation in its own modules. Do not
change Team A files to register a Team B route.

The app factory lists these Team B router modules:

| Team B file | Address area |
|---|---|
| `generaldoctor.orchestration.routes` | Case assessments |
| `generaldoctor.models.routes` | Model administration |
| `generaldoctor.summary.routes` | Clinician summaries |
| `generaldoctor.explanation.routes` | No web address currently specified |
| `generaldoctor.knowledge.routes` | No web address currently specified |

For a delivered route, export an `APIRouter` named `router` from the listed
module's `routes.py`. Write each route without the `/api/v1` prefix; Team A's
app factory adds that prefix. A module without a `router` is recorded as
`pending_team_b` and does not prevent Team A's app from starting. If the module
or a dependency itself is missing, report the exact import and dependency to
Team A; do not edit Team A's app setup.

## Shared services and interfaces

Team A's app setup has these injection points:

| App setting | What Team B supplies |
|---|---|
| `turn_service` | Orchestration service that checks a case and runs an allowed next step. |
| `contacts_provider` | Provider for emergency contact details. |
| `model_registry` | Registry of models and their approval/configuration state. |
| `health_providers` | Providers reporting whether Team B services are ready. |

The slots are wiring points; they do not mean the service or model is approved.
Use only agreed Protocols in `backend/src/generaldoctor/contracts/`. Do not
change a shared contract or Protocol until both team leads and the required
reviewers approve the proposed change. Do not infer pending M1/M2 signatures,
return types, or failure behavior. Raise the gap with both team leads before
implementation.

## Safety and approval gates

The Safety Gate must check the case before any model, health-information
search, or generated explanation is used. A found emergency or a failed check
stops those later steps and uses the safe response.

Sentinel approval has not been granted. Do not change protected safety code or
claim Sentinel approval unless the required independent Sentinel review is
recorded. Model promotion and clinical decision-making remain disabled until
their respective approvals are recorded; no model output may be presented as
a diagnosis. M1/M2 authors cannot satisfy the independent-review requirement
for their own work.
