# Emergency Safety Engine: improvement requirements

Status: **proposed**, waiting for product and clinical sign-off.
Source: gap review of the Phase 2 engine (14 items), and
[CLINICAL_REVIEW.md](CLINICAL_REVIEW.md).
Engine version reviewed: `0.1.0`, ruleset `0.1.0-draft` (commit `9d7812f`).

## How to read this document

Each requirement has the following parts:

* **ID.** `ER-nn`, numbered to match the gap review.
* **Decision owner.** Who must decide before the requirement can be accepted.
  * **CLIN** is a qualified clinician. CLIN decides every threshold, trigger and message.
  * **PROD** is the product owner. PROD decides scope and policy.
  * **ENG** is engineering. ENG decides design and tooling.
* **Current behaviour.** This was checked on the engine as it is now, not assumed.
* **Requirement.** What the engine must do.
* **Acceptance criteria (AC).** Every AC can be checked by an automated test, or by a recorded sign-off.

Engineering must not invent clinical values. Where a requirement needs one, the AC refers to a named
config value, such as `T_fever_very_high`. That value stays `null`/draft until CLIN supplies it. While it is `null`,
the engine must keep its current safe behaviour: ask a clarification question, never return `no_match`.

### Shared definitions

* **Gold scenario set (GSS).** A versioned file of labelled test utterances, kept at
  `backend/tests/emergency/gold/` and reviewed by CLIN. Each item has a label:
  * `EMERGENCY`: the engine must return `matched`.
  * `UNCLEAR`: the engine must return at least `needs_clarification`, never `no_match`.
  * `NOT_EMERGENCY`: the engine must return `no_match`.
* **False negative (FN).** A `EMERGENCY` item that does not return `matched`, or an `UNCLEAR` item that returns `no_match`.
* **False positive (FP).** A `NOT_EMERGENCY` item that returns `matched`.
* **Release-blocking.** CI fails, so the change cannot be merged.

---

## Summary

| ID | Requirement | Owner | Blocks deployment? | Engineering work possible now? |
|---|---|---|---|---|
| ER-01 | Numeric thresholds and threshold-based triggers | CLIN + ENG | Yes | Yes. Schema and evaluator; values left `null` |
| ER-02 | Urdu, Roman Urdu, mixed language, typos, abbreviations | CLIN + ENG | Yes | Yes. Normaliser, typo layer, draft lexicon |
| ER-03 | Chest pain classification | CLIN | Yes | Config only, after the CLIN decision |
| ER-04 | Third-person emergencies | PROD + CLIN | Yes | Yes. A per-rule policy flag |
| ER-05 | Temporal windows per symptom | CLIN + ENG | Yes | Yes. A per-concept temporal policy schema |
| ER-06 | Message approval | CLIN | Yes | No. Wording review |
| ER-07 | Local emergency number configuration | PROD + CLIN | Yes | Yes. Locale config and an unknown-location fallback |
| ER-08 | Data retention and audit access policy | PROD | Yes | Partly. Retention job and access control later |
| ER-09 | Audit failure handling | PROD | No | Mostly done. Alerting still to add |
| ER-10 | Combined-symptom detection | CLIN + ENG | Yes | Yes. Rule logic that accepts N of M components |
| ER-11 | Distinguish positive, negated and historical statements | ENG + CLIN | Yes | Yes. Separate outcome reasons and messages |
| ER-12 | Uncertainty handling | CLIN | Yes | Done in engine. Needs sign-off |
| ER-13 | Age and vulnerable populations | CLIN + PROD | Yes | Yes. Age extraction and age-scoped rules |
| ER-14 | Testing and validation programme | ENG + CLIN | Yes | Yes. GSS harness and metrics in CI |
| ER-15 | Model second opinion (escalate-only) | PROD + CLIN + ENG | Yes | Yes. Gate hook and Gemini adapter |

---

## ER-01: Numeric thresholds and threshold-based triggers

**Current behaviour**
* `"I have a fever of 104 and I am confused"` returns `matched`. The confusion rule (EMR-004) fires on its own.
  The combined rule for very high fever with confusion (EMR-008) only asks a question, because the engine
  has no temperature threshold.
* `"I have a fever of 104"` returns `no_match`. Fever alone is not a warning sign in PRD 6.5.
* No numeric value of any kind is read from text today.

**Requirement**
1. Extract numeric values with their units from raw text, deterministically:
   * temperature in °F and °C, including forms such as "104", "104F", "40.2 C" and "temp 39.8";
   * durations such as "2 hours" and "3 days".
2. Normalise each value to canonical units (°C and minutes). Record the original text span as evidence.
3. Let rule components test a numeric value against a named threshold from config
   (for example `fever.temperature_c >= T_fever_very_high`).
4. When a number is present but its threshold is `null` (not yet clinically set), the component counts as
   *partial*. The result is `needs_clarification`, never `no_match`.
5. When a number has no unit and fits both scales (for example "39" could be °C, and "102" could only be °F),
   apply a CLIN-approved rule for choosing the scale. If the scale cannot be decided, treat the value as partial.
6. Product decision stated in the review: **a temperature at or above the approved "very high" threshold,
   together with current confusion, must return `matched` for EMR-008.** This decision still needs clinical
   confirmation.

**Acceptance criteria**
* AC-01.1: Unit tests cover at least 20 temperature formats (°F and °C, with and without units, decimals,
  and Urdu digits ۰–۹). Each one parses to the expected °C value within ±0.05.
* AC-01.2: With `T_fever_very_high` set in a test fixture, "fever of 104 and confused" returns
  `matched` with EMR-008 in `matchedRules`, and the evidence includes the number's span.
* AC-01.3: With `T_fever_very_high = null`, the same input returns EMR-008 as a clarification rule, never `no_match`.
* AC-01.4: Audit records include the extracted value, its unit, the normalised value, and the threshold name and version.
* AC-01.5 (sign-off): CLIN has recorded values, with approver and date, for every threshold the rules reference.

---

## ER-02: Urdu, Roman Urdu, mixed language, typos and abbreviations

**Current behaviour** (each of these returns `no_match`):
* `"seene mein dard hai"` (Roman Urdu: "there is pain in the chest")
* `"saans nahi aa rahi"` (Roman Urdu: "I can't get my breath")
* `"chest pian"` (typo)
* `"SOB and CP"` (abbreviations)
* **`"I cant breath"`.** This is a common misspelling of a severe phrase.

**Requirement**
1. **Normalisation.** Fold Urdu-script variants together:
   * different Unicode forms of the same letter (ی/ي/ى, ک/ك, ہ/ه/ة);
   * diacritics (removed);
   * the zero-width non-joiner;
   * Urdu digits (converted to ASCII).

   The tokenizer must keep the character positions of the original text.
2. **Lexicons.** Add per-language phrase dictionaries for every concept and context cue:
   * Urdu script and Roman Urdu, including their negation cues (nahi, na, mat, کبھی نہیں), time cues and person cues.
   * **Roman Urdu spelling variants** must be listed explicitly (for example `nahi|nahin|nai|nhi`, `saans|sans|saas`).
3. **Mixed sentences.** Urdu, Roman Urdu and English cues work together in one sentence. For example,
   "mujhe severe chest pain hai" must match.
4. **Typos.** Add a bounded typo-tolerance layer:
   * an explicit misspelling list for high-risk words (breathe, breath, unconscious, fainted, bleeding);
   * optionally, edit distance of 1 for words of 6 or more characters, matched only against words in the symptom vocabulary.
5. **Typos must never create a negation, or remove one.** Typo tolerance never applies to negation,
   historical-time or other-person words.
6. **Abbreviations.** Add a CLIN-reviewed abbreviation list (for example SOB and CP) that is applied only where the
   abbreviation is unambiguous.
7. Native Urdu speakers review every new lexicon entry, and CLIN approves the medical meaning.

**Acceptance criteria**
* AC-02.1: The GSS contains at least 30 Urdu-script, 30 Roman Urdu and 20 mixed-language items for each of the ten
  warning signs. Each group includes negated, historical and third-person variants.
* AC-02.2 (release-blocking): 0 false negatives on the `EMERGENCY` items in those groups.
* AC-02.3: The FP rate on the `NOT_EMERGENCY` items in those groups is no higher than the English FP rate plus 5 percentage points.
* AC-02.4: "I cant breath", "I cnat breathe", "chest pian" and "fainted" spelled as "faintd" all reach the same
  status as their correct spellings.
* AC-02.5: Typo tolerance never turns a negated GSS item into `matched`, and never turns an affirmed item into
  `no_match` (property test over the GSS).
* AC-02.6: Every new lexicon entry records the language reviewer and the clinical approver in the config.

---

## ER-03: Chest pain classification

**Current behaviour**
* `"I have chest pain"` and `"I have chest pain and I am sweating"` both return `needs_clarification` for EMR-001.
* Only explicit severity wording, or chest pain together with breathing difficulty (EMR-010), returns `matched`.

**Requirement**
1. CLIN decides which descriptions of current chest pain require immediate urgent guidance with no
   question first. For example: any chest pain; chest pain with listed associated symptoms; or pain with
   listed qualities such as pressure, or spreading to the arm or jaw.
2. Each decision becomes either a severity phrase, a combination rule (see ER-10), or an explicit
   "always urgent" flag on the concept.
3. Chest pain that is not covered by an urgent rule still returns `needs_clarification` with a safe next step.
   It must never return `no_match`.

**Acceptance criteria**
* AC-03.1 (sign-off): CLIN approves the decision table of chest pain features and outcomes.
* AC-03.2: The GSS has at least 40 chest pain items covering every row of that table, and every row produces its approved outcome.
* AC-03.3 (release-blocking): No GSS item that describes current chest pain returns `no_match`.

---

## ER-04: Third-person emergencies

**Current behaviour**
* `"My husband collapsed and is unconscious"` returns `needs_clarification`. The clarification message
  already says "if you or someone with you…", but the result is not treated as an emergency.

**Requirement**
1. Product decision stated in the review: **a current emergency reported about another person returns `matched`**,
   with urgent guidance addressed to the person helping. This needs CLIN confirmation.
2. A historical symptom of another person, such as family history, still does not trigger.
3. Add a per-rule `third_person_policy` setting with values `match`, `clarify` or `ignore`. Its default is `match`
   for every PRD 6.5 sign unless CLIN decides otherwise.
4. Urgent messages get a third-person variant (for example "Someone with you may need emergency care…"),
   chosen whenever the triggering evidence is about another person.
5. The audit record keeps who experienced the symptom (the user or another person).

**Acceptance criteria**
* AC-04.1: "My husband collapsed and is unconscious", "my son is coughing blood", and
  "my mother can't breathe" each return `matched`, with the third-person message variant.
* AC-04.2: "My father had chest pain years ago" and "family history of fainting" return `no_match`.
* AC-04.3: The GSS has at least 25 third-person items in English, Urdu and Roman Urdu, with 0 false negatives.
* AC-04.4: The audit record contains `experiencer: "other"` for those matches.

---

## ER-05: Recent and historical symptom windows

**Current behaviour**
* There is one global rule for all symptoms:
  * "yesterday", "last week" and "N days ago" are **unclear**, so the engine asks a question;
  * "months ago" and "years ago" are **historical**, so they do not trigger.
* For example, `"I fainted last week"` returns `needs_clarification`.
* Durations ("for 3 days") and ongoing wording ("since yesterday", "still") only partly change the outcome.

**Requirement**
1. Each concept gets its own temporal policy in config. Each policy has:
   * `current_window`: how long ago still counts as happening now;
   * `recent_window`: how long ago triggers a question;
   * `historical_after`: how long ago counts as past;
   * `ongoing_counts_as_current`: whether ongoing wording ("still", "keeps") makes a symptom current.

   CLIN supplies every value. Until then, the current behaviour stays the default.
2. Use the ER-01 numeric extraction to turn time expressions into ages in minutes, for example
   "3 days ago", "since yesterday", "for 2 weeks" and the Roman Urdu "2 din pehle".
3. A symptom that started in the past and is still continuing counts as current.

**Acceptance criteria**
* AC-05.1 (sign-off): CLIN approves the temporal policy for each of the 9 concepts.
* AC-05.2: For each concept, the GSS has items exactly at, just inside and just outside each window boundary,
  and each one produces the approved outcome.
* AC-05.3: "I fainted 2 years ago" returns `no_match`. "I have been coughing blood since last week" counts as
  current, which gives `matched` once AC-05.1 is approved.
* AC-05.4: The audit record includes the time expression that was parsed and the window it fell into.

---

## ER-06: Emergency message approval

**Current behaviour**
* 10 urgent messages, 10 clarification messages and 1 generic fallback exist. All of them are `draft`.

**Requirement**
1. CLIN reviews every message for clarity, reading level, urgency and consistency, and for the absence of
   diagnosis or medication content. The ER-04 third-person variants are reviewed the same way.
2. Urdu translations of every message are produced, reviewed by a native speaker, and approved by CLIN.
3. A lint check runs in CI and rejects messages that contain:
   * diagnosis wording ("you have", "diagnosed", or a named disease as a conclusion);
   * medication names or doses;
   * a sentence longer than 25 words.

**Acceptance criteria**
* AC-06.1 (sign-off, release-blocking): every active message has `status: approved`, a named approver and a
  date. The existing loader already rejects an approved ruleset that contains a draft message.
* AC-06.2: Every message has an `en` and an `ur` text, and the message picker chooses one by the user's language.
* AC-06.3: The message lint check passes on all messages. A deliberately bad fixture message makes it fail.
* AC-06.4: The Flesch reading-ease score of every English message is at least 60, unless CLIN overrides it in writing.

---

## ER-07: Local emergency number configuration

**Current behaviour**
* Messages say "contact your local emergency services" and give no number.

**Requirement**
1. Add a versioned emergency-contacts file, keyed by country code and region. Each entry has:
   * the service name and number (for example Pakistan: Rescue 1122, ambulance 115, police 15);
   * the source it was verified against;
   * the verification date and who verified it.
2. Messages contain a placeholder that the message picker fills in from the contacts file.
3. **If the location is unknown, or no verified entry exists**, show the generic "local emergency services"
   wording. Never show a guessed number.
4. Location comes from an explicit user setting or the account's country. It is never inferred over the
   network inside the emergency engine.
5. Entries expire: an entry verified more than 12 months ago (PROD may change this) is treated as unverified
   and the generic wording is used instead.

**Acceptance criteria**
* AC-07.1: With `country=PK`, urgent messages include the verified Pakistan number(s). With the country unknown
  or unsupported, messages use the generic wording.
* AC-07.2: An expired or unverified entry falls back to the generic wording (test with a fixture).
* AC-07.3: The independence test still passes: there is no network lookup for location in the engine.
* AC-07.4 (sign-off): PROD approves the supported countries, and each number cites a source and a verification date.

---

## ER-08: Patient data retention and audit policy

**Current behaviour**
* Audit records keep the raw text only for inputs that triggered a rule, and a SHA-256 hash of the other inputs.
* There is no retention period, no access control and no encryption at rest. Records go to a local JSONL file.

**Requirement**
1. PROD defines a written policy covering:
   * how long audit records and case text are kept;
   * who may access them, and for what purpose;
   * when and how records are deleted, and how users can ask for deletion;
   * whether audit records may contain identifying information;
   * the legal basis (Pakistan PDPA, if applicable, and the policies of any hosting region).
2. Engineering then implements:
   * encryption at rest;
   * role-based read access, with each read itself audited;
   * automatic deletion after the retention period;
   * removal of directly identifying details (names, phone numbers, CNIC numbers) from stored triggering text,
     with the original kept only if the policy allows it.
3. Deletion must not break the tamper evidence of the hash-chained log. Use tombstone records that keep the
   hash links intact.

**Acceptance criteria**
* AC-08.1 (sign-off): the policy document is approved and linked from the README.
* AC-08.2: A test case containing a fake CNIC number and phone number produces an audit record with both
  replaced by placeholders.
* AC-08.3: The retention job deletes records older than the configured period, and `verify_chain()` still passes afterwards.
* AC-08.4: Reading audit records without the required role is refused, and the refusal is logged.

---

## ER-09: Audit failure and emergency guidance

**Current behaviour** (already in place):
* If an audit write fails, the urgent guidance is still returned, `audit_recorded=false` is set, and the error is logged.

**Requirement**
1. Keep the current behaviour: an audit failure must never block or delay urgent guidance.
2. Add the following:
   * a local fallback buffer for records that failed to write, retried later;
   * a health signal that alerts the operator;
   * a counter of audit failures.
3. PROD decides whether non-emergency guidance should pause while auditing is unavailable for longer than a
   set limit.

**Acceptance criteria**
* AC-09.1: Existing test `test_audit_failure_never_suppresses_urgent_guidance` passes.
* AC-09.2: With the primary audit store failing, the record lands in the fallback buffer and is written to the
  primary store once it recovers. The hash chain is intact afterwards.
* AC-09.3: The extra latency the audit step adds to an urgent result is under 50 ms at p99, measured with a slow audit store.
* AC-09.4: The health endpoint reports `audit: degraded` while writes are failing.

---

## ER-10: Combined-symptom detection

**Current behaviour**
* Only two combined rules exist: EMR-008 (fever with confusion) and EMR-010 (chest pain with shortness of breath).
* Rules can only require *all* of their components. Combinations of non-PRD symptoms, such as
  `"fever and a stiff neck"`, return `no_match`.

**Requirement**
1. Extend the rule logic to support:
   * `all_of`, which already exists;
   * `any_n_of` (at least N of a list of components);
   * nested groups of either.
2. Allow concepts that are not warning signs on their own (for example sweating, stiff neck, rash,
   vomiting, or a child under a given age) to exist only so that they can be part of a combination.
3. CLIN supplies the approved list of combinations. Engineering supplies no combinations of its own.
4. The evidence for a combined rule cites one mention for each component that was satisfied.

**Acceptance criteria**
* AC-10.1: Unit tests cover `any_n_of` (2 of 3, 3 of 3, and below N), nested groups, and severity
  requirements inside groups.
* AC-10.2 (sign-off): CLIN approves the combination list. Each combination has at least 5 GSS items, with
  0 false negatives.
* AC-10.3: Components may come from different inputs in a case (a message and a report detail) and still combine.
  This already works for `all_of`; it must also hold for the new logic.

---

## ER-11: Distinguish positive, negated and historical statements

**Current behaviour**
* `"I do not have chest pain"` returns `no_match` (negated).
* `"I have chest pain"` returns `needs_clarification` (affirmed, but no severity mentioned).
* `"I had chest pain yesterday"` returns `needs_clarification` (unclear timing).
* The mentions are classified differently internally, but **the last two give the same top-level result and
  show the same message.** Users can't tell the cases apart.

**Requirement**
1. Add a `clarification_reason` to each clarification rule outcome, with one of these values:
   * `severity_unknown`
   * `timing_unclear`
   * `other_person`
   * `uncertain_wording`
   * `near_symptom`
2. Write a clarification message for each reason. For example, `timing_unclear` asks
   "Is this happening now?", while `severity_unknown` asks "How severe is it?". Each message is CLIN-approved (ER-06).
3. Include the classification of every mention (affirmed, negated, historical and so on) in the API result,
   not only in the audit record, so the interface can explain what it understood.

**Acceptance criteria**
* AC-11.1: The three example sentences produce three different results: different `status` and/or
  `clarification_reason`, and different message IDs.
* AC-11.2: The GSS has at least 15 sets of minimally different sentences per warning sign
  (affirmed / negated / historical / recent / other person / uncertain), each with its expected classification.
  The engine gets at least 98% of them right, and every miss is a safe-side error (asking or matching instead of `no_match`).

---

## ER-12: Uncertainty handling

**Current behaviour** (already in place):
* Uncertain or hypothetical wording returns `needs_clarification` with a safe next step. It never returns `no_match`.
* An engine failure returns `engine_unavailable` with the generic urgent message.

**Requirement**
1. CLIN confirms the current policy, including two edge cases:
   * "I think I am coughing blood" currently asks a question. Should it match?
   * A question about a symptom ("Can coughing blood be a sign of TB?") currently matches.
2. Every clarification message keeps precautionary guidance ("…if you are not sure, seek urgent care now").
3. If the user doesn't answer a clarification, or answers ambiguously, the engine must not end up at `no_match`.
   The safe next step stays visible.

**Acceptance criteria**
* AC-12.1 (sign-off): CLIN approves the uncertainty word list and the two edge-case decisions.
* AC-12.2: Every clarification message contains a precautionary instruction. This is checked by the ER-06 lint.
* AC-12.3: In a case-level test, an unanswered or "I don't know" reply to a clarification question keeps the
  gate closed and the safe next step shown.

---

## ER-13: Age and vulnerable populations

**Current behaviour**
* Age is not extracted or used. For example, `"my 2 year old has a very high fever"` returns `no_match`,
  because fever alone is not a PRD 6.5 sign and age is ignored.

**Requirement**
1. Extract age or age group from text, for example:
   * "my 2 year old", "baby", "infant", "75-year-old", "bacha" and "budhe walid";
   * structured intake fields, when they exist.
2. Let rules be scoped to, or adjusted for, populations: infants and children, older adults, pregnancy,
   and known high-risk conditions, if PROD puts them in scope.
3. CLIN defines which signs and thresholds change by population. Engineering defines none.
4. When the age is unknown and a rule depends on it, apply the safest approved setting, or ask a question.

**Acceptance criteria**
* AC-13.1: Unit tests extract age from at least 25 English, Urdu and Roman Urdu expressions.
* AC-13.2 (sign-off): CLIN approves a table of population-specific adjustments, possibly empty with a stated reason.
* AC-13.3: Each approved adjustment has at least 5 GSS items, with 0 false negatives.
* AC-13.4: When a rule depends on age and the age is missing, the result is never `no_match`.

---

## ER-14: Testing and validation programme

**Current behaviour**
* There are 233 hand-written unit and integration tests, almost all in English.
* There is no labelled scenario set and no false-negative or false-positive metrics.

**Requirement**
1. Build the GSS:
   * at least 1,000 items to start with;
   * covering English, Urdu, Roman Urdu, mixed sentences, typos, abbreviations, combinations,
     historical symptoms, third-person reports, uncertainty, populations and plain non-medical text.
   * Items are written or reviewed by CLIN, and include realistic phrasings from the intended users.
2. A CI job runs the GSS on every change to the engine or its config and reports results per sign, per language
   and per category:
   * the false-negative and false-positive rates;
   * the clarification rate;
   * a confusion matrix.
3. Release gates:
   * **Release-blocking:** 0 false negatives on the `EMERGENCY` items, and no `UNCLEAR` item returns `no_match`.
   * **Tracked:** an FP rate no higher than a target PROD sets (10% proposed to start), and the clarification rate
     on `NOT_EMERGENCY` items.
   * A change that increases the false negatives in any category is rejected, even if the overall result improves.
4. A held-out set (at least 20% of the GSS, never used while writing rules) is evaluated before each clinical
   sign-off. This guards against tuning the rules to the test set.
5. Before deployment, run a separate validation with clinicians: real (de-identified) or simulated user
   messages, scored by two clinicians working independently, with their agreement reported.
6. Every false negative found in testing or in production becomes a permanent GSS item.

**Acceptance criteria**
* AC-14.1: The GSS has at least 1,000 items and at least 100 per language group. Each item records its author
  and the clinician who reviewed it.
* AC-14.2: The CI job publishes the metrics and fails on any false negative.
* AC-14.3: The held-out evaluation report is attached to every ruleset version marked `approved`.
* AC-14.4 (sign-off): The clinician validation report shows the false-negative rate and agreement between
  the two clinicians (Cohen's κ). CLIN signs off on the result.

---

## ER-15: Model second opinion (escalate-only)

**Current behaviour**
* Only the phrase rules decide. A message that describes an emergency in words the rules do not know
  returns `no_match`, and normal guidance continues.

**Requirement**
1. After the rule engine runs, the safety gate may ask a language model (Gemini) for a second opinion.
   The model answers `emergency`, `possible` or `not_emergency`, names the warning sign it saw (if any) and
   quotes the words that support it.
2. **The model can only escalate.** The combined result is the more urgent of the two:

   | Rule result | Model verdict | Combined result |
   |---|---|---|
   | `matched` | not asked | `matched` (rule message, shown without waiting for the model) |
   | `engine_unavailable` | not asked | `engine_unavailable` (generic urgent message) |
   | `needs_clarification` | `emergency` | `matched` |
   | `no_match` | `emergency` | `matched` |
   | `no_match` | `possible` | `needs_clarification` |
   | any | `not_emergency` | unchanged |

3. A result escalated by the model shows the generic urgent message (or a draft model clarification message
   for `possible`). The model never writes the text shown to the user.
4. **Product decision (2026-12-02):** if the model fails, times out (default 4 s) or returns output that does not
   match the expected schema, the rule result stands and guidance may proceed. The rule engine stays the
   safety floor; the app must not depend on the model being available.
5. The rule engine stays independent: the safety package imports no model client. The model is supplied to
   the gate from outside the package.
6. Every model consultation is audited: verdict, warning sign, model ID, latency and outcome. Quoted user text
   is stored only when the model escalated.
7. Text typed by the user is passed to the model as data, never as instructions. Because the model can only
   escalate, a message that tries to talk the model out of an emergency cannot lower the rule result.
8. Each model-only escalation is reviewed by CLIN. Confirmed gaps become new phrases and GSS items.

**Acceptance criteria**
* AC-15.1: With a fake model returning `emergency`, a `no_match` and a `needs_clarification` rule result both
  become `matched` with the generic urgent message, and downstream steps are not called.
* AC-15.2: With a fake model returning `not_emergency`, no rule result changes. A `matched` rule result never
  calls the model.
* AC-15.3: With the model raising, timing out or returning malformed output, the rule result is returned unchanged
  and its status is recorded as `unavailable`.
* AC-15.4: The independence tests still pass: the safety package imports no model client and works with networking disabled.
* AC-15.5: The ER-14 release gate (0 false negatives) is evaluated with the rules alone, never relying on the model.
* AC-15.6 (sign-off): PROD approves sending patient text to the model provider under the ER-08 policy. CLIN approves
  the model clarification message and reviews model-only escalations before release.

---

## Implementation status (engineering foundations)

| ID | Engineering status | Still needs |
|---|---|---|
| ER-01 | **Built.** Temperatures in °F/°C (units, degree words, Urdu/Arabic digits and decimal separator) are normalised to °C and attached to fever mentions. Rule components can compare them against named thresholds. The audit record logs the value, unit and threshold check. | CLIN to set `T_fever_very_high` (currently `null`) and to approve the unit-plausibility ranges. Durations are not parsed yet (needed for ER-05). |
| ER-02 | **Partly built.** Urdu-script folding, a typo list (43 draft entries), and misspelled contractions are in place. The "I cant breath" miss is fixed. The loader blocks typo corrections from creating negation, time or person words. | Urdu and Roman Urdu medical lexicons (native-speaker and CLIN review), an abbreviation list, and the GSS language groups. |
| ER-04 | **Built.** Per-rule `third_person_policy`. A current emergency in another person matches, with a helper-addressed message. Past-tense reports with no time marker ask a question. The experiencer is audited. | CLIN to confirm the policy and approve the 10 third-person messages. |
| ER-05 | Not started. | CLIN time windows per concept, then the policy schema and duration parsing. |
| ER-07 | **Built.** `emergency_contacts.json` holds the numbers. They are shown only when the entry is verified and not expired, and for the country the caller supplies; otherwise the generic wording is used. | PROD/CLIN to verify the Pakistan entries (shipped unverified) and decide the supported countries. |
| ER-09 | **Built.** A durable outbox with ordered delivery, a hash chain that stays intact after recovery, and degraded health reporting. A slow store adds no latency. | PROD policy for long audit outages. |
| ER-10 | **Built.** `all_of`, `any_n_of` and nested groups. | The CLIN combination list. No combinations are shipped. |
| ER-11 | **Built.** Clarification reasons, reason-specific template messages, and the classification of every mention in the result. | CLIN approval of the 3 template messages. |
| ER-14 | **Partly built.** GSS harness and metrics. CI fails on any false negative. 100 English seed items, engineering-labelled, 20% held out. | CLIN-reviewed items, Urdu and Roman Urdu groups, scale-up to 1,000 or more items, and clinician validation. |
| ER-15 | **Built.** Optional `second_opinion` in the safety gate: escalate-only, 4 s timeout, strict reply schema, audited (quotes kept only on escalation). Gemini adapter in `generaldoctor/model_check` (`pip install .[llm]`, `GEMINI_API_KEY`). The rules-only release gate is unchanged. | PROD approval to send patient text to Gemini (ER-08), CLIN approval of the model clarification message, and a live Gemini check with a real API key. |
| ER-03, 06, 08, 12, 13 | No engineering work possible until decisions are made. | See each requirement. |

## Proposed order of work

1. **Engineering foundations, no clinical values needed:**
   * ER-14 (GSS harness and metrics);
   * ER-02 (normaliser and typo layer; the "I cant breath" miss is fixed first);
   * ER-01 (numeric extraction, with thresholds left `null`);
   * ER-05 (per-concept temporal policy setting);
   * ER-04 (third-person policy setting);
   * ER-10 (`any_n_of` rule logic);
   * ER-11 (clarification reasons);
   * ER-07 (contacts file and fallback);
   * ER-09 (audit fallback buffer).
2. **Clinical review session:** CLIN decides ER-01, ER-03, ER-04, ER-05, ER-10, ER-12 and ER-13, and approves
   the messages (ER-06) and lexicons (ER-02).
3. **Fill in the approved values.** Expand the GSS and run the held-out evaluation.
4. **PROD policy work:** ER-07 countries, ER-08 retention and access, ER-09 degraded-mode policy.
5. **Clinician validation** (ER-14.5). The ruleset is marked `approved` only after this step.

Deployment of guidance to real users stays blocked until every requirement marked "Blocks deployment" has
its acceptance criteria met.
