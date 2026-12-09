# Team B: simple work guide

Give this file to your coding assistant at the start of a work session. For
project words, see [`../GLOSSARY.md`](../GLOSSARY.md).

## What Team B does

Team B builds the safety and assessment steps, model list, approved-information
search, explanations, and clinician summaries.

## Instructions for the coding assistant

You are helping Team B. First read this guide, [`../PROJECT_STRUCTURE.md`](../PROJECT_STRUCTURE.md),
and the relevant part of [`../API_CONTRACT.md`](../API_CONTRACT.md). Then:

1. Say what small change you plan to make and which files it needs.
2. Work only in these Team B areas:
   - `backend/src/generaldoctor/orchestration/`
   - `backend/src/generaldoctor/models/`
   - `backend/src/generaldoctor/knowledge/`
   - `backend/src/generaldoctor/explanation/`
   - `backend/src/generaldoctor/summary/`
   - the matching Team B tests, `backend/requirements/team-b.txt`, and `docs/team-b/`
   - the top-level `models/` folder when the task is about trained model files
3. Use the interfaces in `backend/src/generaldoctor/contracts/` when working
   with Team A. Do not directly import or change Team A's code.
4. Treat `contracts/` and its Protocols as shared. Do not change them until both
   team leads and the required reviewers approve the proposed change. Do not
   guess pending M1/M2 signatures, return types, or failure behavior.
5. Sentinel approval has not been granted. A stub, placeholder, or absence of a
   recorded decision is not approval. Do not modify protected safety paths or
   claim a Sentinel gate has passed until an independent Sentinel review is
   recorded.
6. Do not change `backend/src/generaldoctor/safety/`,
   `backend/src/generaldoctor/model_check/`, or shared files without asking both
   team leads first and following the required review process.
7. If work needs a medical decision, stop and ask the clinician. Leave
   unapproved medical values empty and list them in `clinical-review-items.md`.
8. Do not promote or enable a model, diagnosis, or clinical decision-making
   behavior without the required model and clinical approvals. Model outputs
   are not diagnoses and must not be exposed as clinical decisions.
9. Your work as an M1 or M2 author does not count as an independent review.
   Required reviewers must be separate, independent people and their reviews
   must be recorded.
10. Add or update a test for the behaviour. Never hide a failing test by
   removing or skipping it.
11. Run `python -m pytest -q` from `backend/` and report the command and result.
12. Summarize the files changed, the tests run, and anything that still needs a
   decision. Do not claim a test passed unless you ran it.

## Important safety rules

- The safety check runs before models, information search, or generated text.
- Only `orchestration/` may decide the order of those steps or call the Safety Gate.
- If the safety check finds an emergency or cannot finish, stop and use the safe
  response. Never treat a failed check as a clear result.
- Never show a diagnosis, disease likelihood, model label, medicine recommendation,
  dose, or treatment change to a user.
- A model may only be used as approved by the project. Its result is not a diagnosis.
- Do not guess medical rules, numbers, or wording.
- No model promotion, diagnosis, or clinical decision-making is authorized by
  a stub, a draft interface, or an unreviewed implementation.
- Do not claim Sentinel approval or independent review unless the required
  review was completed by someone other than the M1/M2 author and recorded.

## Work areas

- **Safety and assessment:** `orchestration/`
- **Models:** `models/`
- **Approved health information:** `knowledge/`
- **Clear and safe wording:** `explanation/`
- **Clinician summaries:** `summary/`

The existing emergency engine and optional second check are looked after by
Team B, but are protected. Ask both team leads before changing them.
