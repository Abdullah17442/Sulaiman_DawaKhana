# The 5 signal types

**Owner:** shared (changes only by Shared Change Request after `v0-baseline`).
Signals are how roles (see `roles.md`) and teams talk to each other. Use them in pull request comments and in the SIGNALS line of the Cycle Report (`Agent.md`). Every signal names who sent it (role or person), what it is about (file, behaviour or interface) and, where required below, a reason.

| Signal | It means | Required content | Blocks? | Example (this project) |
| --- | --- | --- | --- | --- |
| **Proposal** | "I suggest we do this." | What and why | No | Add a `ContactsProvider` Protocol to `contracts/` so `platform` does not import `safety`. |
| **Objection** | "I see a problem, with a reason." | A reason and a plausible path to harm | **Yes**, until answered | Mapping `engine_unavailable` to `no_match` would hide an emergency when the engine fails. |
| **Approval** | "This is OK to go ahead." | The evidence (test output, diff reviewed) | No, but ships nothing alone | Ownership check added to every case route, all-routes test passes, full suite and gold set green. |
| **Observation** | "FYI, this does not block." | A fact | Never | The gate re-check takes longer on cases with many messages; measured, not yet a problem. |
| **Escalation** | "We can't agree, need a higher call." | Both positions, stated fairly | Blocks the affected change until decided | Team A wants to store the safety block re-derived; Team B says it must be stored as given. |

## Rules

1. **An objection must always carry a reason.** "I don't like it" is not an objection.
2. **An objection blocks until it is answered.** It is closed only when the sender accepts the answer or an escalation decides it. Do not keep arguing an objection that has been genuinely answered.
3. **Approval needs evidence and cannot be given to your own work.** The role (or session) that produced a change may not approve it. See "Independence" in `roles.md`.
4. **Observations never block.** If it should block, it is an objection.
5. **Who may send what.** Any role may send Proposals, Objections and Observations. Approvals: the Reviewer approves code, the Test Architect approves the tests, the Sentinel approves safety and security, the Product Manager approves scope, the Release Coordinator approves shipping. A role only approves within its own lane.
6. **Escalation path.** Sage first (when roles disagree), then Release Coordinator (ship or hold), then the team lead. Two teams that disagree escalate to both team leads. A disagreement about a **clinical value, wording or threshold** goes to the clinician owner (CLIN) and is never decided by engineering.
7. **Safety objections stand.** A Sentinel objection about safety or policy cannot be overridden by the Sage, the Product Manager or deadline pressure. Only the Sentinel withdrawing it, or a human lead with written reasons, closes it.
8. **Unresolved blocking signals stop the release.** Release Coordinator ships only when no Objection or Escalation is open.