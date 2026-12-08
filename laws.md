# Engineering Laws

The rules every change in this project must follow.
**Owner:** shared (changes only by Shared Change Request after `v0-baseline`).
**Related:** `Agent.md` (the full TDD laws, LAW-TDD-001 to 011, and the gates), `roles.md`, `Signals.md`, `MODEL_CONTEXT.md`.

| Law | Title | Detail |
|---|---|---|
| ENG-4.1 | Atomic TDD | Full text is LAW-TDD-001 to LAW-TDD-010 in `Agent.md` |
| ENG-4.2 | Commit conventions | LAW-TDD-011 in `Agent.md` |
| ENG-5.2 | CI/CD pipeline | below |
| ENG-6.1 | Security by design | below |
| ENG-7.1 | Clinical safety | below |
| ENG-8.1 | Module boundaries and ownership | below |

---

## ENG-4.1: Atomic TDD

**In simple words:** write the failing test first, make it pass with the smallest code, and commit each behaviour on its own.

- **Red:** write a test for the new behaviour and watch it fail, for the right reason.
- **Green:** write the smallest amount of code that makes the test pass. Run the whole suite.
- **Refactor:** clean up while keeping all tests green.
- **Commit:** one behaviour per commit. Don't bundle unrelated changes.
- Never weaken, delete or skip a test to get to green.

## ENG-4.2: Commit conventions

**In simple words:** every commit says what it does and which requirement it serves.

- The message is in the imperative mood and ends with the requirement ID, for example `Keep the rule result when the model second opinion fails (ER-15)`.
- One behaviour per commit (ENG-4.1).
- The commit touches only paths the author's team owns (ENG-8.1).

## ENG-5.2: CI/CD pipeline

**In simple words:** code reaches users only through the automated pipeline. No manual deploys, no skipped stages.

- Every change goes through the pipeline: ownership guard, then tests, then the gold set, then build. A deploy stage is added only once a deployment target is agreed (`docs/deployment.md`); until then nothing is deployed by hand either.
- Required stages, which may never be skipped or disabled: the ownership guard, the full test suite including architecture boundary tests, and the gold scenario set. **Any missed emergency fails the build.**
- No deploying by hand from a local machine.
- If a stage fails, fix the cause rather than bypassing the stage. A merge conflict means the ownership guard was bypassed: stop and fix ownership, do not resolve by hand.

## ENG-6.1: Security by design

**In simple words:** build security in from the first line. Check ownership, validate input, protect secrets and health data.

- **Check ownership:** confirm that the current user owns or is allowed to access each resource before reading or changing it. Another user's resource returns **404**, not 403, so IDs cannot be probed.
- **Validate input:** treat all external input as untrusted and validate it at the boundary: text length and control characters, file type by content (magic bytes) and not by extension, upload size, decompression limits, JSON Schema for structured inputs.
- **Protect secrets:** never hard-code or commit keys, tokens or passwords. Load them from environment variables or a secret manager.
- **Protect health data:** do not log message text, report content, lab values or identifiers beyond what the audit design requires. Send user text to an external model only when the case consent allows it and the product has approved the data policy. Send it as data, never mixed into instructions.
- **Untrusted code and files:** `.joblib` and `.pt` model files execute code when loaded. Check the SHA-256 hash before loading and prefer ONNX or safetensors. Store uploads outside the web root under generated names.
- **Urgent guidance is never blocked** by audit, history, idempotency or rate-limit failures.

## ENG-7.1: Clinical safety

**In simple words:** the product gives guidance, not diagnosis. When in doubt, resolve towards safety.

- **No diagnosis reaches a user:** no diagnosis, prescription, medication name or dose, treatment plan, disease probability, model class label or model-quoted evidence.
- **Fail closed:** any failure in the safety path becomes `engine_unavailable` with urgent guidance, never "safe". A failure in a later step is a `service_error`, not a safety verdict.
- **A safety result is never an HTTP error.** `matched`, `needs_clarification` and `engine_unavailable` return HTTP 200 with the message.
- **Never invent clinical values.** Thresholds, mappings and message wording are named config values that stay `null` or draft until the clinician owner supplies them. While a value is `null`, the safe behaviour is to ask or fall back, **never** `no_match`.
- **The second opinion only escalates.** A model can make a result more urgent but never less.
- **The safety engine keeps working with no network, no LLM and no third-party packages.**
- Every clinical value left empty is listed in `docs/team-x/clinical-review-items.md`, and a test proves the code behaves safely while it is empty.

## ENG-8.1: Module boundaries and ownership

**In simple words:** every file has exactly one owner, and modules talk only through agreed interfaces.

- `OWNERSHIP.toml` maps every path to `team_a`, `team_b` or `shared`. A team changes only its own paths.
- Shared and frozen paths (`contracts/`, `safety/`, `model_check/`, `pyproject.toml`, the shared docs, the existing CI, the gold set) change only by a **Shared Change Request**: one pull request approved by both team leads, which both teams then merge. It is never copied by hand.
- Cross-team code talks only through Protocols in `contracts/`. No module reads another module's tables; modules refer to each other by ID.
- Only `orchestration/` calls the gate, a disease model, RAG or Gemini to produce user guidance. `safety/` imports nothing outside itself.
- Import boundaries are enforced by tests in `backend/tests/architecture/`.