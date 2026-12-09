# Team A: simple work guide

Give this file to your coding assistant at the start of a work session. For
project words, see [`../GLOSSARY.md`](../GLOSSARY.md).

## What Team A does

Team A builds the parts users interact with: the app setup, conversations,
saved user details, report and image uploads, and action records.

## Instructions for the coding assistant

You are helping Team A. First read this guide, [`../PROJECT_STRUCTURE.md`](../PROJECT_STRUCTURE.md),
and the relevant part of [`../API_CONTRACT.md`](../API_CONTRACT.md). Then:

1. Say what small change you plan to make and which files it needs.
2. Work only in these Team A areas:
   - `backend/src/generaldoctor/platform/`
   - `backend/src/generaldoctor/cases/`
   - `backend/src/generaldoctor/context/`
   - `backend/src/generaldoctor/reports/`
   - `backend/src/generaldoctor/imaging/`
   - `backend/src/generaldoctor/audit/`
   - the matching Team A tests and `backend/requirements/team-a.txt`
   - `docs/team-a/`
3. Team A is responsible for `platform/app.py`. Proceed with the Phase 0.3 app skeleton and
   include Team A routers without waiting for Team B route stubs. Do not edit
   Team B implementation files or couple Team A business code directly to Team B
   implementations; optional router loading belongs only at the app composition
   root.
4. Team B routers are optional at this stage. The app factory records a
   `pending_team_b` status when a Team B module has no exported `router`.
   If a missing Team B module or dependency prevents startup, isolate that
   optional inclusion within Team A's composition root (or a Team A-owned
   placeholder), mark it `# TODO: Team B`, and report the exact hook needed.
   Do not hide unrelated import errors.
5. Treat `backend/src/generaldoctor/contracts/` as shared. Read and use only
   agreed interfaces; do not change a Protocol or other shared contract until
   both team leads and the required reviewers approve the proposed change.
   If signatures or failure behavior are still pending, do not guess them.
6. Add or update a test for the behaviour. Never hide a failing test by
   removing or skipping it.
7. Run `python -m pytest -q` from `backend/` and report the command and result.
8. Summarize the files changed, the tests run, any `pending_team_b` integrations,
   and anything that still needs a decision. Do not claim a test passed unless
   you ran it.

## Important safety rules

- Check that a user can only access their own information.
- Keep urgent safety messages intact and do not delay them for storage or logging.
- Do not write a diagnosis, medicine recommendation, dose, or treatment change.
- Do not guess medical rules or values. Leave unapproved values empty and list
  them in `clinical-review-items.md`.

## Team B connection

Team A owns the app setup and the router inclusion points. It can start with
Team B route modules that do not yet export a router; those modules remain
pending and are not represented as delivered or approved. When Team B supplies
its routers and services, connect them at the documented hooks without changing
Team B implementation files. See [`integration-points.md`](integration-points.md)
for the exact hand-off points.
