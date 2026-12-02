# Emergency Safety Engine

Implements PRD GDM-E5 (emergency safety), GDM-S14 (urgent guidance on match)
and GDM-S15 (emergency checks ahead of explanations).

**Independent by construction.** It uses only the standard library and never
calls Gemini or any LLM, RAG, OCR, disease models, external APIs or the
network. `tests/emergency/test_independence.py` enforces this.

**Optional model second opinion (ER-15).** `SafetyGate(engine, second_opinion=...)`
can also ask a model (Gemini, via `generaldoctor.model_check.gemini`) after the
rules return `no_match` or `needs_clarification`. The model can only escalate:
`emergency` turns either result into `matched` with the generic urgent message,
and `possible` turns `no_match` into a clarification (`MSG-MODEL-CLARIFY`).
Rule matches never wait for the model. A model error, a timeout (4 s by default)
or a malformed reply leaves the rule result unchanged. Each consultation is
audited as a `model_second_opinion` record.

```python
from generaldoctor.model_check.gemini import GeminiSecondOpinion   # pip install .[llm]
gate = SafetyGate(EmergencySafetyEngine(), second_opinion=GeminiSecondOpinion.from_env(),
                  audit_sink=sink)
```

## Flow

```
raw text ──► text.tokenize ──► matcher: concept phrases ──► context cues ──► severity ──► rules
                                   (longest match)        (negation, time,
                                                           experiencer,
                                                           uncertainty)
                                         │
             engine (fail-closed wrapper: validate input, load + self-test rules,
                     run matcher in a timed worker, check consistency,
                     resolve messages, audit)
                                         │
                                   EmergencyEvaluation
                                         │
             SafetyGate.check / run_guarded at every Checkpoint
             → downstream runs only after a successful no_match
```

## Result statuses

| status | meaning | user sees | explanations |
|---|---|---|---|
| `matched` | an emergency rule fired | urgent message(s) for matched rules | withheld |
| `needs_clarification` | a sign was mentioned but context is unclear | clarification question with a safe next step | withheld |
| `no_match` | evaluation **completed** and nothing was found | nothing | allowed |
| `engine_unavailable` | the engine could not complete an evaluation | generic urgent-care message | withheld |

`engine_unavailable` is never collapsed into `no_match`. Failure reasons:
`config_missing`, `config_unreadable`, `config_corrupt`, `config_invalid`,
`config_incomplete`, `config_self_test_failed`, `config_unavailable`,
`invalid_input`, `timeout`, `exception`, `message_resolution_failed`,
`inconsistent_result`, `engine_crashed` (raised by the gate).

## Rules (`config/emergency_rules.json`)

* **Concepts**: symptom dictionaries split into tiers.
  * `phrases`: the symptom is present.
  * `severe_phrases`: inherently severe wording, such as "can not breathe".
  * `clarify_phrases`: near-symptoms that need a question, such as "feel faint".
  * `exclusion_phrases`: non-symptom uses, such as "confused about my results".
* **Rules**: each rule is an `all_of` list of concepts, each with
  `requires_severity`. There is one rule per PRD 6.5 warning sign, and the
  loader refuses a configuration that lacks any of the ten.
* **Context lexicon**: ConText-style cues with direction (forward, backward,
  bidirectional), a scope window and terminators. The cue categories are
  negation, historical, recent_unclear, current, other_experiencer and
  uncertainty, plus pseudo-triggers (for example "not getting better") that
  are deliberately ignored.
* **Messages**: an urgent message and a clarification message per rule.
* **Approval**: every rule, message and the ruleset carries
  `clinical_approval`. A status of `approved` requires a named approver and a
  date. A ruleset cannot claim approval while any active rule or message is
  still a draft.

Phrase grammar: `a|b` means alternatives, `word?` is optional, `<num>` matches
a quantity and `,` matches a comma. Matching is exact: there is no stemming
and no fuzzy matching.

## Assertion resolution (per mention)

1. An exclusion phrase overlaps the mention: **excluded**.
2. A negation cue is in scope: **negated**. If an uncertainty cue is also in
   scope, the result is **uncertain** instead.
3. A historical cue is in scope and no current cue is: **historical**. If the
   sentence contains a current cue anywhere else, the result is **uncertain**.
4. An other-experiencer cue is in scope: **other_experiencer**, which leads to
   clarification.
5. A recent-but-unclear cue (for example "yesterday" or "3 days ago") is in
   scope and no current cue is: **uncertain**.
6. An uncertainty cue is in scope: **uncertain**.
7. Otherwise: **affirmed**.

A rule is **matched** when every component has an affirmed, non-clarify-tier
mention that meets its severity requirement. It **needs clarification** when
every component is at least mentioned as affirmed-without-severity, uncertain
or other-person. Conflicting mentions resolve towards safety: one affirmed
mention is enough.

## Fail-safe

Every loaded configuration must pass a self-test before use. One canonical
sentence per warning sign must match, and plain sentences must not. A
configuration that is valid JSON but useless therefore still fails closed.
`evaluate()` never raises. `SafetyGate.can_retry()` returns true only after
the engine is operational again.

## Audit

Each evaluation produces one audit record. It contains:
* the rule id and version, the evidence, the result and the timestamp;
* the input source and the approval status;
* the failure reason, if any;
* every mention that was considered, including negated ones.

Raw text is stored only for inputs that triggered a rule; other inputs are
stored as a SHA-256 hash. `JsonlFileAuditSink` hash-chains records, and
`verify_chain()` detects tampering. A failed audit write is logged but never
suppresses urgent guidance.
