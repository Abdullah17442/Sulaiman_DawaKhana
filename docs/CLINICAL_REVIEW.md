# Emergency engine: decisions that need clinical review

**Status: no item below has been clinically approved.** Every rule, lexicon
and message in `backend/src/generaldoctor/safety/emergency/config/emergency_rules.json`
is marked `draft`. Engineering wrote them as a starting point for review. They
are not clinical judgement.

To approve an item, a named clinician sets
`clinical_approval = {status: "approved", approved_by, approved_at}` on the
item. The loader rejects an approval that has no approver or no date. It also
rejects a ruleset marked approved while any of its active items is still a
draft.

## A. Trigger conditions (per PRD 6.5 sign)

| Rule | Sign | Draft trigger | Question for reviewers |
|---|---|---|---|
| EMR-001 | Severe chest pain | chest-pain phrase + severity word nearby | Should *any* current chest pain trigger urgent guidance, not only "severe"? |
| EMR-002 | Severe breathing difficulty | breathing phrase + severity, or inherently severe wording ("can't breathe", "gasping") | Is the list of inherently severe phrases acceptable? |
| EMR-003 | Fainting | any current fainting phrase (no severity needed) | Should recent fainting (yesterday, days ago) match or ask? It currently asks. |
| EMR-004 | Confusion | any current confusion phrase | "Confused how/why/what…" currently asks instead of matching. Acceptable? |
| EMR-005 | Coughing blood | any current mention | Does the amount matter? |
| EMR-006 | Severe weakness/numbness | phrase + severity, or "can't move my arm", "face drooping", "one side numb" | Should "sudden" count as severe? It currently does **not**. |
| EMR-007 | Severe bleeding | phrase + severity, or "won't stop", "a lot of blood", "spurting" | Are these acceptable proxies for "severe"? |
| EMR-008 | Very high fever + confusion | fever with "very/extremely/dangerously high" + confusion | **No numeric temperature threshold is defined.** "Fever of 104" counts as *not* very high and asks. Please provide a threshold, or confirm that the question is correct. |
| EMR-009 | Severe dehydration | phrase + severity | "Can't keep fluids down" and "haven't urinated" currently **ask** and do not match. Should they match? Is there a duration threshold? |
| EMR-010 | Chest pain + shortness of breath | both present now, any severity | Confirm. |

## B. Thresholds
* **No numeric clinical thresholds exist** (temperature, duration, urine output, blood volume).
* Engineering windows (not clinical, but they affect sensitivity):
  * `scope_window_tokens` = 8: how far negation, time and other context cues reach.
  * Severity window: 4 words before and 5 after.

## C. Synonyms
Each concept's `phrases`, `severe_phrases`, `clarify_phrases` and `exclusion_phrases` need review. Known gaps:
* **Urdu / Roman Urdu are not covered**, for example "seene mein dard" (chest pain) or "saans nahi aa rahi" (can't breathe). This is likely the biggest gap for the intended users.
* No typo tolerance: "chest pian" does not match.
* "Dizzy" is not treated as near-fainting. "Vomiting blood" and blood in urine or stool are not covered; they are not in PRD 6.5.

## D. Negation handling
* Cues: no, not, never, without, deny, "free of", "negative for", "went away", "has stopped", and others.
* Scope ends at "but/however/…", at "I", "and" or "my", or after 8 words.
* Pseudo-negations are ignored, for example "not getting better" and "can't stop coughing".
* Over-triage: "Never have I coughed blood" matches, because the scope ends at "I".

## E. Past (historical) symptoms
* These are **not** an emergency: "last year", "N months/years ago", "history of", "as a child".
* "Yesterday", "last night", "last week" and "N days/weeks ago" are treated as **unclear** and lead to a clarification question.
* Current markers ("now", "today", "N minutes/hours ago", "still", "again") override past markers.
* A past mention in a sentence that also has a current marker leads to a clarification question.
* Question: what time window separates "recent" (still relevant) from "past"?

## F. Symptoms belonging to someone else (updated for ER-04)
* Product decision, pending clinical confirmation: a **current** emergency in another person **matches**. Example: "my husband collapsed and is unconscious". It is shown with a draft message addressed to the person helping (`MSG-URGENT-3P-*`).
* A report that uses a past-event word ("fainted", "had", "experienced", and others; see `context.past_event`) and has no current marker still **asks**. Example: "My father experienced fainting".
* Clearly historical reports, and family history, do not trigger.
* Each rule has a `third_person_policy` that can be set to `match_if_current`, `clarify` or `ignore`. All rules are currently `match_if_current`.

## F2. New draft items added during ER work (all need review)
* **Typo list** (`normalization.spelling_variants`, 43 entries). For example, "breth" is read as "breathe" and "unconcious" as "unconscious". Misspelled contractions are read like the correct form, for example "cnat" as "can't".
* **Temperature threshold** `T_fever_very_high`: **unset (null)**. Until it is set, a stated temperature counts as "very high" only through words such as "very high".
* **Unit-plausibility ranges** for numbers with no unit: 30–45 is read as °C and 86–113 as °F. Values outside both ranges are ignored.
* **Clarification templates.** These cover unclear timing, another person and uncertain wording. Each template names the symptom (`MSG-CLARIFY-TIMING`, `-OTHER`, `-UNCERTAIN`).
* **Emergency contacts.** The Pakistan entries (Rescue 1122, Edhi 115) ship **unverified**, so they are not shown. Coverage varies by region.

## F3. Model second opinion (ER-15, all need review)
* Gemini is asked after the phrase rules whenever they do not match. It can only make the result **more** urgent.
* A model `emergency` verdict shows the generic urgent message, even when no rule matched. Confirm this is acceptable.
* A model `possible` verdict on a `no_match` shows a new draft message, `MSG-MODEL-CLARIFY`: "Some of what you described could need urgent care. Is this happening now, and is it severe? If you are not sure, seek urgent medical care now or contact your local emergency services."
* The model's instruction lists the 10 PRD warning signs plus examples beyond them: stroke signs, severe allergic reaction, seizure, suicidal intent, poisoning, a seriously unwell infant. Please review this list (`generaldoctor/model_check/gemini.py`).
* Product decision (2026-12-02): if the model fails or takes longer than 4 seconds, the rule result stands.
* Every model-only escalation is audited with the quoted words. Please review these regularly; confirmed gaps should become new phrases.
* Sending patient text to Google (Gemini) needs the ER-08 data policy first.

## G. Unclear and hypothetical symptoms
* "might", "may", "maybe", "I think", "not sure if", "what if", "if", "worried about" and similar lead to **needs_clarification**, never to no_match.
* "I think I am coughing blood" therefore asks rather than matching. Confirm this.
* Questions about a symptom ("Can coughing blood be a sign of TB?") currently **match**. This over-triages; confirm.

## H. Conflicting statements
* If any affirmed mention exists, the rule fires, even if the same symptom is denied elsewhere. Confirm.
* Information gathered across a case accumulates, and nothing retracts an earlier statement. For example, "I have chest pain" followed later by "it's gone now" keeps the earlier mention. Confirm.

## I. Messages
* There are 10 urgent and 10 clarification messages, plus the generic fallback.
* **The generic fallback wording comes from the Phase 2 brief** and is marked draft.
* Messages say "local emergency services" and contain **no local number** (for example 1122 or 115 in Pakistan). Localisation needs a decision.
* No message diagnoses a condition or mentions medication. Please verify the wording.

## J. Operational policies needing sign-off
* An audit failure does not block guidance (the failure is logged). Should it block instead?
* Audit records store the raw triggering text, which is patient data. Retention policy is still to be defined.
* The evaluation timeout defaults to 2 seconds; on timeout the engine fails closed.
