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

## F. Symptoms belonging to someone else
* Text such as "My father/mother/he/she…" is not attributed to the user. It leads to a **clarification question** with a safe next step ("if you or someone with you…").
* If it is also clearly in the past, it is not an emergency.
* Question: should a *current* emergency in someone else (for example "my husband collapsed and is unconscious") **match** instead of asking? The current behaviour is to ask, and the message tells the user to seek urgent care.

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
