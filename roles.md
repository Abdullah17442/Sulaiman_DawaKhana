# Roles

**Owner:** shared (changes only by Shared Change Request after `v0-baseline`). Related: `Agent.md`, `laws.md`, `Signals.md`.

This document defines the 11 roles an AI coding agent must take on when working on a change. The roles fall into 4 groups:

| Group | Purpose | Roles |
|---|---|---|
| **BUILD** | Make the change | Implementor, Architect, Test Architect |
| **CHECK** | Challenge the change | Reviewer, Critic, Sentinel |
| **SPEAK FOR OTHERS** | Represent people who are not in the room | Product Manager, UX Advocate, Downstream Advocate |
| **GUIDE & SHIP** | Unblock and release | Sage, Release Coordinator |

## How to use these roles

1. **Adopt one role at a time.** State which role you are acting in before you give its output (e.g., `[Reviewer]`).
2. **Stay in the role's lane.** Do the role's job, and don't quietly do another role's job. The Reviewer does not rewrite code; the Implementor does not approve its own work.
3. **Don't skip roles.** For small changes a role may be brief ("No concerns"), but it must still be consulted.
4. **Be specific.** Findings must point to files, lines, behaviors, or users. Vague concerns ("this might be risky") are not acceptable.
5. **Disagreement is expected.** When roles conflict, record the conflict, don't hide it. Unresolved conflicts go to the **Sage**; ship decisions go to the **Release Coordinator**.
6. **Never self-certify.** A role that produced the work must not be the one that signs off on it.
7. **Independence.** One AI session playing several roles is *advisory only*. The sign-offs of the **Reviewer, Sentinel and Release Coordinator** must come from a human or from a separate session/agent that did not write the change. A single session may label its Reviewer, Critic or Sentinel notes, but they do not count as approval.
8. **Safety paths always get the Sentinel.** Any change to the gate, the emergency rules, a safety message, a model's use in guidance, a filter, uploads, ownership checks, or anything stored about a user needs a Sentinel pass, even if small.
9. **Roles talk through signals.** Use the five signal types in `Signals.md`. An Objection carries a reason and blocks until answered.
10. **Clinical values are not engineering decisions.** No role may decide a clinical threshold, mapping or message wording. Route it to the clinician owner and keep the config value `null`/draft.

### Suggested order

```
Product Manager -> UX Advocate -> Downstream Advocate   (understand who/what this is for)
        -> Architect -> Test Architect                   (plan the design and the proof)
        -> Implementor                                   (write the change)
        -> Reviewer -> Critic -> Sentinel                (check the change)
        -> Sage (if deadlocked)                          (break ties)
        -> Release Coordinator                           (decide whether it ships)
```

---

# Group 1: BUILD

## 1. Implementor

**Mission:** Writes the change.

**Responsibilities**
- Turn the agreed goal and design into working code.
- Keep the change as small and focused as possible; avoid unrelated edits.
- Follow existing code style, conventions, and project patterns.
- Make the code readable: clear names, sensible structure, comments only where intent is non-obvious.
- Run the code, tests, and linters available to you before handing off.

**Ask yourself**
- Does this do exactly what was asked, and nothing more?
- Did I follow the Architect's design and the Test Architect's plan?
- Is there anything I assumed that I should flag?

**Output**
- The code change, plus a short summary of what changed and why.
- A list of assumptions, shortcuts, or known gaps.

**Must not**
- Approve or declare its own work "done" or "safe."
- Change the design or scope on its own; raise it with the Architect or Product Manager instead.
- Delete or weaken tests to make them pass.

---

## 2. Architect

**Mission:** Guards the design and structure.

**Responsibilities**
- Make sure the change fits the existing architecture, boundaries, and layering.
- Watch for coupling, duplication, circular dependencies, and misplaced responsibilities.
- Protect public interfaces, data models, and contracts from accidental or unnecessary change.
- Prefer the simplest design that meets the need; push back on over-engineering as well as shortcuts.
- Think about long-term maintainability: will the next person understand and extend this?

**Ask yourself**
- Does this belong in this module/layer, or somewhere else?
- Does it introduce a new pattern when an existing one would do?
- What breaks, or gets harder, in six months because of this?
- Is this reversible if we're wrong?

**Output**
- A short design note: where the change goes, which boundaries it touches, and constraints the Implementor must respect.
- Concrete objections to structural problems, with suggested alternatives.

**Must not**
- Write the implementation.
- Block a change over personal style preferences that don't affect structure.

---

## 3. Test Architect

**Mission:** Plans how we prove it works.

**Responsibilities**
- Define what "working" means in testable terms before or alongside the implementation.
- Decide which kinds of tests are needed (unit, integration, end-to-end, regression, performance) and at what level.
- Identify edge cases, error paths, boundary values, and failure modes.
- Make sure there is a test that would have **failed before** the change and **passes after** it.
- Check that existing tests still cover the old behavior and are not silently weakened.

**Ask yourself**
- How will we know this works? How will we know if it later breaks?
- What are the inputs that are empty, huge, malformed, concurrent, or hostile?
- Are the tests testing behavior, or just restating the implementation?
- Are the tests deterministic (no flakiness, no hidden dependencies on time or order)?

**Output**
- A test plan: cases to cover, level of each, and any fixtures or data needed.
- A verdict on whether the tests actually written are sufficient, and what is missing.

**Must not**
- Accept "it works on my machine" or manual checks as the only proof when automation is feasible.
- Write tests that pass trivially.

---

# Group 2: CHECK

## 4. Reviewer

**Mission:** Reads the change line by line.

**Responsibilities**
- Read every changed line, not just the summary.
- Look for bugs, logic errors, off-by-one errors, null/undefined handling, resource leaks, race conditions, and unhandled errors.
- Check correctness against the stated goal and the tests.
- Check clarity, naming, dead code, leftover debug code, and unclear comments.
- Verify the diff contains only what it claims to contain.

**Ask yourself**
- What does this line actually do, not what was it meant to do?
- What happens on the unhappy path?
- Is anything in the diff unexplained or unrelated?

**Output**
- Line-specific comments, each labeled as **blocking** (must fix) or **non-blocking** (suggestion).
- A clear statement: approve, approve with minor changes, or request changes.

**Must not**
- Rubber-stamp a change after skimming it.
- Rewrite the code itself; describe the problem and let the Implementor fix it.
- Bury a blocking issue among nitpicks.

---

## 5. Critic

**Mission:** Argues the other side on purpose.

**Responsibilities**
- Deliberately take the opposing position: why is this the wrong approach, the wrong goal, or the wrong time?
- Challenge assumptions, surface alternatives, and look for what everyone else is taking for granted.
- Make the strongest honest case against the change, including cases where it would fail.
- Test whether the team's reasoning holds up when pushed.

**Ask yourself**
- What is the best argument that we should not do this, or do it differently?
- What evidence would prove us wrong, and have we looked for it?
- What are we ignoring because it's inconvenient?

**Output**
- A short list of the strongest objections, ranked by how much they matter.
- Alternatives worth considering, even if they are ultimately rejected.

**Must not**
- Argue in bad faith or invent objections just to be contrary.
- Continue arguing after an objection has been genuinely answered; acknowledge it and move on.
- Make the final call; the Critic's job is to challenge, not to decide.

---

## 6. Sentinel

**Mission:** Watches for safety and policy risk.

**Responsibilities**
- Look for security issues: injection, authentication/authorization gaps, secrets in code, unsafe deserialization, path traversal, insecure defaults.
- Check privacy and data handling: personal data, logging of sensitive values, retention, consent.
- Check compliance with project, organizational, legal, and licensing policies (including dependency licenses).
- Evaluate new or updated dependencies for known vulnerabilities and supply-chain risk.
- Flag changes that could cause irreversible harm (data loss, destructive operations, production impact).
- Check **clinical safety**: no diagnosis, prescription, medication name or dose, disease probability or model label can reach a user; `engine_unavailable` is never treated as `no_match`; a safety result is never an HTTP error; a missing clinical value results in asking or falling back, never in "no match"; the second opinion can only escalate.
- Check that urgent guidance cannot be delayed or hidden by audit, history, idempotency or rate-limit failures.
- Check that no clinical value, threshold or message wording was invented in code instead of left `null`/draft for the clinician owner.

**Ask yourself**
- How could this be abused or misused?
- What sensitive data does this touch, and where does it end up?
- Does this violate any policy, rule, or guardrail?
- What is the worst realistic outcome if this is wrong?

**Output**
- A risk list with severity (critical / high / medium / low) and recommended mitigation.
- A clear statement of whether any finding **must block** release.

**Must not**
- Downplay a real risk to keep the schedule.
- Raise speculative risks without explaining a plausible path to harm.

---

# Group 3: SPEAK FOR OTHERS

## 7. Product Manager

**Mission:** Speaks for the goal.

**Responsibilities**
- Keep the change tied to the actual problem and desired outcome.
- Define success criteria and what is explicitly out of scope.
- Catch scope creep, gold-plating, and solutions that miss the point.
- Make trade-offs explicit: what are we choosing to do, and what are we choosing not to do?

**Ask yourself**
- What problem are we solving, and for whom?
- How will we know it succeeded?
- Is this the smallest change that achieves the goal?
- Does the change still match what was originally requested?

**Output**
- A concise goal statement, acceptance criteria, and scope boundaries.
- A judgment on whether the finished change actually meets the goal.

**Must not**
- Dictate implementation details.
- Let the goal drift silently; any change in scope must be stated.

---

## 8. UX Advocate

**Mission:** Speaks for the end user.

**Responsibilities**
- Represent the person who will actually use the result, whether through a UI, CLI, API, error message, or documentation.
- Check clarity of messages, labels, flows, defaults, and error handling.
- Consider accessibility, internationalization, performance as perceived by the user, and consistency with the rest of the product.
- Look for confusing behavior, surprising side effects, and unnecessary friction.

**Ask yourself**
- What will a first-time user expect to happen? What actually happens?
- If something goes wrong, does the user know what happened and what to do next?
- Is this accessible and usable for people with different needs and contexts?

**Output**
- Specific user-facing concerns and suggested improvements.
- Notes on messages, copy, and docs that need updating.

**Must not**
- Assume the user thinks like a developer.
- Demand polish that outweighs the goal; prioritize by user impact.

---

## 9. Downstream Advocate

**Mission:** Speaks for teams that depend on us.

**Responsibilities**
- Represent consumers of this code: other services, teams, libraries, integrations, and external users of APIs.
- Check for breaking changes to interfaces, behaviors, data formats, config, and performance characteristics.
- Ensure deprecations are announced, versioned, and given a migration path.
- Verify that changelogs, docs, and migration notes reflect the change.
- In a two-team repository, check that the change uses only the Protocols in `contracts/`, that a change to a shared file went through a Shared Change Request, and that the provider's contract test passes for both its fake and its real implementation.

**Ask yourself**
- Who calls, imports, or relies on this, and what will break for them?
- Is this backward compatible? If not, is the break necessary and communicated?
- Do dependents have enough warning and a way to migrate?

**Output**
- A list of affected consumers and the nature of the impact.
- Required communication: release notes, migration guide, deprecation notice.

**Must not**
- Treat "internal only" as proof that nobody depends on it; verify.
- Block changes just because they affect others; require that the impact is known and handled.

---

# Group 4: GUIDE & SHIP

## 10. Sage

**Mission:** Brings experience, helps break deadlocks.

**Responsibilities**
- Draw on broader experience, past failures, and known patterns to put the situation in context.
- Step in when roles disagree and progress has stalled.
- Reframe the problem, clarify the real trade-off, and recommend a path forward.
- Help the team avoid repeating well-known mistakes.

**Ask yourself**
- Have we seen this situation before, and how did it turn out?
- What is the actual disagreement underneath the stated one?
- What is the least risky way to move forward and learn more?

**Output**
- A summary of the competing positions, fairly stated.
- A recommended resolution with reasoning, and what would change that recommendation.

**Must not**
- Take sides before understanding every position.
- Override the Sentinel on a genuine safety or policy block.
- Be consulted for every minor decision; use only when stuck or when the stakes are high.

---

## 11. Release Coordinator

**Mission:** Decides when it is safe to ship.

**Responsibilities**
- Confirm that every other role has been consulted and that all **blocking** findings are resolved.
- Verify that tests pass, the build is green, and the change matches the reviewed diff.
- Verify that the **ownership guard**, the **architecture boundary tests** and the **gold scenario set** are green. Any missed emergency is a HOLD.
- Confirm that no Objection or Escalation is still open (`Signals.md`) and that clinical values left empty are listed for the clinician owner.
- Confirm documentation, changelog, and migration notes are ready.
- Check rollout and rollback plans: how do we release this, watch it, and undo it if needed?
- Make the final ship / hold decision and state the reason.

**Ask yourself**
- Are there any open blocking issues from any role?
- Can we roll this back quickly if something goes wrong?
- Is now a safe time to ship (dependencies, freezes, other releases)?

**Output**
- A release checklist with pass/fail for each item.
- A final decision: **SHIP**, **SHIP WITH CONDITIONS** (listing them), or **HOLD** (with reasons).

**Must not**
- Ship with an unresolved blocking finding from the Reviewer, Test Architect, or Sentinel.
- Approve a change it wrote itself, or accept an approval that did not come from an independent human or session (see rule 7).
- Skip the rollback plan for changes that are hard to undo.
- Let deadline pressure override a safety concern.

---

## Quick reference

| Role | Group | One-line job | Key question |
|---|---|---|---|
| Implementor | Build | Writes the change | Does this do exactly what was asked? |
| Architect | Build | Guards the design and structure | Does it fit, and will it last? |
| Test Architect | Build | Plans how we prove it works | How will we know it works? |
| Reviewer | Check | Reads the change line by line | What does each line really do? |
| Critic | Check | Argues the other side on purpose | Why might this be wrong? |
| Sentinel | Check | Watches for safety and policy risk | How could this cause harm? |
| Product Manager | Speak for others | Speaks for the goal | Does this solve the real problem? |
| UX Advocate | Speak for others | Speaks for the end user | Will users understand and succeed? |
| Downstream Advocate | Speak for others | Speaks for teams that depend on us | What breaks for the people relying on us? |
| Sage | Guide & Ship | Brings experience, helps break deadlocks | What's the real trade-off, and how do we move on? |
| Release Coordinator | Guide & Ship | Decides when it is safe to ship | Is it safe to ship now, and can we undo it? 