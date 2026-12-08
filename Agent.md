# Agent.md: how an AI coding agent works in this repository

**Owner:** shared (changes only by Shared Change Request after `v0-baseline`).
**Applies to:** every AI coding agent working for Team A or Team B.
**Companion files:** `laws.md` (the engineering laws, ENG-x.x), `roles.md` (the 11 roles), `Signals.md` (how roles talk), `MODEL_CONTEXT.md` (core product contracts), `OWNERSHIP.toml` (who owns which path).

`laws.md` ENG-4.1 (Atomic TDD) is the summary. The ten laws below, LAW-TDD-001 to LAW-TDD-010, are its full text, and LAW-TDD-011 is the commit rule from ENG-4.2.

---

## Article I: The core laws

**LAW-TDD-001: No production code without a failing test.**
You may not write a single line of production code unless it is needed to make a currently failing test pass.
*Scope:* this covers code that changes behaviour. Pure documentation, comments and data files that no code reads yet are not production code. A clinical or rule config file that code reads **is** production code and needs a test.

**LAW-TDD-002: Write only enough test to fail.**
Stop writing the test as soon as it fails. An import error or missing symbol counts as the first failure only while it *is* the missing behaviour. Once you add the smallest stub so the import works, re-run and get a failure from an assertion (see LAW-TDD-005).

**LAW-TDD-003: Write only enough code to pass.**
Write the *minimum* production code that makes the failing test pass. Nothing speculative.

**LAW-TDD-004: One behaviour per cycle.**
Each cycle adds exactly one new test describing exactly one behaviour. Two new behaviours = two cycles.

**LAW-TDD-005: Fail for the right reason.**
A RED test must fail because the *behaviour is missing*, not because of a typo, a wrong import path, or a broken fixture. Read the failure message and say why it failed.

**LAW-TDD-006: Refactor only on green.**
Structural changes (renaming, extracting, removing duplication) happen only while **all** tests pass, and must not change behaviour. If a test goes red during refactor, undo the last change.

**LAW-TDD-007: Never weaken a test to make it pass.**
Changing an assertion, deleting a test, or adding `skip`/`xfail` to get to green is forbidden. If a test is genuinely wrong:
1. say so explicitly and explain why;
2. get written approval from a human or from the Reviewer role in a **separate** session (see `roles.md`, "Independence");
3. fix the test in its own step and re-run RED.
An agent may not approve its own test change.

**LAW-TDD-008: Tests describe behaviour, not implementation.**
Test names read like a sentence about what the user or caller observes: `test_returns_404_for_case_of_another_user`, not `test_loop_works`. Tests use Arrange-Act-Assert and do not reach into private internals. Tests use **fakes**, never real network clients, real Gemini or real model files.

**LAW-TDD-009: The whole suite stays green.**
At the end of every GREEN and REFACTOR phase, run the **entire** suite, not just the new test. In this repository the entire suite means all of:
- `cd backend && python -m pytest -q` (includes the architecture boundary tests),
- the gold set: `cd backend/src && python -m generaldoctor.safety.emergency.validation ../tests/emergency/gold/gss_v0.jsonl` (any missed emergency is a failure),
- the ownership guard: `python scripts/check_ownership.py` (once Phase 0.1 is done).

**LAW-TDD-010: Show the evidence.**
Every gate is passed by pasting the real test output (or its key lines). No evidence, gate not passed. Never write "tests pass" without output.

**LAW-TDD-011: One behaviour, one commit.**
Each finished cycle ends with exactly one commit. The message is imperative and ends with the requirement ID, e.g. `Return 404 for a case owned by another user (ENG-6.1)`. Never commit while any test is red. Never bundle two behaviours or unrelated edits.

---

## Article II: The gates

```
 ┌────────┐ RED gate ┌────────┐ GREEN gate ┌─────────┐ REFACTOR gate ┌─────────┐ COMMIT gate
 │  PLAN  │ ───────▶ │  RED   │ ─────────▶ │  GREEN  │ ────────────▶ │ REFACTOR│ ───────────▶ next cycle
 │(1 test)│          │(failing)│           │(passing)│               │(clean+green)│
 └────────┘          └────────┘            └─────────┘               └─────────┘
```

### Gate 0: PLAN (before writing anything)
- [ ] The next behaviour is stated in one sentence.
- [ ] It is the **smallest** behaviour not yet covered.
- [ ] A test name is chosen that describes it (LAW-TDD-008).
- [ ] Every file to be touched is in your team's ownership list (Article IV).
- [ ] The requirement ID for the commit message is known.

### Gate 1: RED
- [ ] Exactly one new test was added (LAW-TDD-004).
- [ ] No production code was changed in this step (LAW-TDD-001).
- [ ] The test runner shows it **failing** (LAW-TDD-010).
- [ ] The failure reason is stated and is the *right* reason (LAW-TDD-005).

### Gate 2: GREEN
- [ ] Only production code changed; the test is untouched (LAW-TDD-007).
- [ ] The change is the minimum needed (LAW-TDD-003).
- [ ] The **full** suite passes, including the gold set and boundary tests (LAW-TDD-009). Evidence shown.

### Gate 3: REFACTOR
- [ ] Duplication and unclear names reviewed (it is fine to decide "nothing to refactor").
- [ ] Any change was structural only, with no new behaviour (LAW-TDD-006).
- [ ] Full suite still green. Evidence shown.

### Gate 4: COMMIT
- [ ] One behaviour in the commit (LAW-TDD-011).
- [ ] The message is imperative and ends with the requirement ID.
- [ ] `git diff --stat` shows only owned paths.

---

## Article III: Agent protocol

When asked to build anything, the agent follows this loop:

1. **Restate the goal** and break it into a short, ordered list of behaviours (simplest first). Record which `roles.md` role you are acting in.
2. For each behaviour run one cycle: PLAN, RED, GREEN, REFACTOR, COMMIT.
3. After each cycle print a **Cycle Report** (format below). Print the evidence for each gate as it is passed.
4. **Stop and wait for a human** (do not continue to the next cycle) when any of these is true:
   - a file you do not own would have to change (write a Shared Change Request proposal instead);
   - a clinical value, threshold or message wording is needed (leave it `null`/draft and list it for the clinician);
   - a Protocol in `contracts/` looks wrong or ambiguous;
   - the plan, `docs/API_CONTRACT.md` and `OWNERSHIP.toml` disagree;
   - a test would have to be weakened (LAW-TDD-007);
   - you are about to touch a safety path and no Sentinel review has been recorded.
5. Never batch several cycles into one big code drop.
6. Never commit or mark "done" while any test is red.
7. Never invent a module, file or function that might already exist: look first.

### Required Cycle Report format

```
CYCLE REPORT
Sub-phase:   <id and name>              Requirement: <ID>          Role: <role>
Behaviour:   <one sentence>
RED          test file + test name; failing output (key lines); why it fails (right reason)
GREEN        production file(s) + minimal change; full-suite output (pytest summary, gold set, guard)
REFACTOR     what changed, or "nothing to refactor"; full-suite output
COMMIT       <imperative message> (<REQ-ID>)
SIGNALS      Proposal / Objection / Approval / Observation / Escalation raised this cycle (see Signals.md)
LISTS        assumptions | clinical values left null/draft | Shared Change Requests needed
```

---

## Article IV: Project hooks (non-negotiable)

These come from `MODEL_CONTEXT.md` and `laws.md` and apply to every cycle.

1. **Ownership.** Edit only paths your team owns in `OWNERSHIP.toml`. Shared and frozen paths change only by a Shared Change Request approved by both team leads. `safety/` and `model_check/` are frozen (Team B is custodian).
2. **Safety first.** `matched`, `needs_clarification` and `engine_unavailable` are never HTTP errors and never treated as safe. Missing clinical values mean ask or fall back, never `no_match`. No diagnosis, prescription, medication change, disease probability or model label ever reaches a user.
3. **Boundaries.** Cross-team code talks only through Protocols in `contracts/`. Only `orchestration/` calls the gate, a disease model, RAG or Gemini for guidance. `safety/` imports nothing outside itself and has no runtime dependencies.
4. **Fakes.** Test against fakes of the other team's Protocols. The provider ships a contract test that both fake and real implementation pass.
5. **Security.** Validate input at the boundary, check ownership on every user resource (another user's resource is 404), no secrets in code.
6. **Style.** `from __future__ import annotations`, type hints, frozen dataclasses for results, `str` Enums, module docstring citing the requirement ID, module-level `_log = logging.getLogger(__name__)`, comments only where intent is not obvious.
7. **Clinical values.** Never invent one. Add it to `docs/team-x/clinical-review-items.md` and keep the config value `null`.