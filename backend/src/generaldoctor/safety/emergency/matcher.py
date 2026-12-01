"""Deterministic raw-text emergency matcher.

Works directly on the user's raw text. No LLM, no network, no model.

Pipeline per input:
  1. tokenize into sentences of normalised tokens (text.py)
  2. find concept mentions with the rule dictionaries (longest phrase wins)
  3. decide each mention's assertion from its context
  4. attach severity evidence
  5. evaluate every rule over all mentions from all inputs
"""

from __future__ import annotations

import dataclasses
import operator
from dataclasses import dataclass
from typing import Sequence

from .models import (
    Assertion,
    EvaluationStatus,
    MatchReport,
    Mention,
    Quantity,
    RuleOutcome,
    SafetyInput,
    ThresholdCheck,
)
from .phrases import PhraseMatch, PhraseSet
from .quantities import extract_temperatures
from .rules import (
    CLARIFICATION_REASONS,
    TIER_CLARIFY,
    TIER_SEVERE,
    Concept,
    Rule,
    RuleComponent,
    RuleSet,
)
from .text import Token, apply_spelling_variants, tokenize

_OPS = {">=": operator.ge, ">": operator.gt, "<=": operator.le, "<": operator.lt}

# Mention levels for rule evaluation.
_NONE, _PARTIAL, _FULL = 0, 1, 2


_PSEUDO = "pseudo"
_FORWARD, _BACKWARD, _BOTH = "forward", "backward", "bidirectional"


@dataclass(frozen=True)
class _Cue:
    """A context trigger found in a sentence, with the token range it governs."""

    category: str
    source: str
    scope: frozenset[int]


class RawTextMatcher:
    def __init__(self, ruleset: RuleSet):
        self.ruleset = ruleset
        ctx = ruleset.context
        entries: list[tuple[str, str]] = [(p.source, _PSEUDO) for p in ctx.pseudo_triggers.phrases]
        for name, cat in ctx.categories.items():
            for direction, ps in ((_FORWARD, cat.forward), (_BACKWARD, cat.backward),
                                  (_BOTH, cat.bidirectional)):
                entries.extend((p.source, f"{name}:{direction}") for p in ps.phrases)
        # One combined set so that the longest cue wins ("not sure if" beats "not").
        self._cues = PhraseSet(entries)

    # ------------------------------------------------------------------ public

    def evaluate(self, inputs: Sequence[SafetyInput]) -> MatchReport:
        mentions: list[Mention] = []
        for index, item in enumerate(inputs):
            for sentence in tokenize(item.text):
                sentence = apply_spelling_variants(sentence, self.ruleset.spelling_variants)
                mentions.extend(self._mentions_in_sentence(item, index, sentence))

        matched, clarifications = [], []
        for rule in self.ruleset.rules:          # already in priority order
            outcome = self._evaluate_rule(rule, mentions)
            if outcome is None:
                continue
            (matched if outcome.status is EvaluationStatus.MATCHED else clarifications).append(outcome)

        if matched:
            status = EvaluationStatus.MATCHED
        elif clarifications:
            status = EvaluationStatus.NEEDS_CLARIFICATION
        else:
            status = EvaluationStatus.NO_MATCH
        return MatchReport(status, tuple(matched), tuple(clarifications), tuple(mentions))

    # --------------------------------------------------------------- mentions

    def _mentions_in_sentence(self, item: SafetyInput, index: int,
                              sentence: list[Token]) -> list[Mention]:
        words = [t.norm for t in sentence]
        found = [(concept, m) for concept in self.ruleset.concepts.values()
                 for m in concept.mentions.find_all(words)]
        concept_tokens = {i for _, m in found for i in range(m.start, m.end)}
        cues = self._cues_in(words, concept_tokens)
        temperatures = extract_temperatures(words, self.ruleset.context.unitless_temperature_ranges)
        out = []
        for concept, m in found:
            assertion, modifiers = self._assertion(concept, words, m, cues)
            severity = self._severity(concept, words, m)
            out.append(Mention(
                concept_id=concept.concept_id,
                tier=m.tag,
                assertion=assertion,
                severe=m.tag == TIER_SEVERE or severity is not None,
                matched_text=_quote(item.text, sentence, m.start, m.end),
                phrase=m.source,
                char_start=sentence[m.start].start,
                char_end=sentence[m.end - 1].end,
                input_index=index,
                source=item.source,
                severity_text=None if severity is None
                else _quote(item.text, sentence, severity.start, severity.end),
                modifiers=modifiers,
                past_form=self._past_form(words, m),
                quantity=self._quantity(concept, words, m, temperatures, item.text, sentence),
            ))
        return out

    def _quantity(self, concept: Concept, words: list[str], m: PhraseMatch,
                  found: list[Quantity], text: str, sentence: list[Token]) -> Quantity | None:
        """The first quantity inside, or within the window around, the mention."""
        spec = concept.quantity
        if spec is None:
            return None
        stops = self.ruleset.context.severity.stop_words
        for q in found:
            if q.start < m.end and q.end > m.start:
                pass                                              # overlaps the phrase
            elif q.end <= m.start and m.start - q.end <= spec.window_before:
                if any(words[i] in stops for i in range(q.end, m.start)):
                    continue
            elif q.start >= m.end and q.start - m.end <= spec.window_after:
                if any(words[i] in stops for i in range(m.end, q.start)):
                    continue
            else:
                continue
            return dataclasses.replace(q, raw_text=_quote(text, sentence, q.start, q.end))
        return None

    def _past_form(self, words: list[str], m: PhraseMatch) -> bool:
        """Is the mention reported with a past-event verb (in or just before it)?"""
        ctx = self.ruleset.context
        if any(w in ctx.past_event_words for w in words[m.start:m.end]):
            return True
        stops = ctx.severity.stop_words | _words(ctx.terminators)
        for i in range(m.start - 1, max(-1, m.start - 1 - ctx.past_event_window), -1):
            if words[i] in stops:
                break
            if words[i] in ctx.past_event_words:
                return True
        return False

    def _cues_in(self, words: list[str], concept_tokens: set[int]) -> list[_Cue]:
        ctx = self.ruleset.context
        window = ctx.scope_window_tokens
        general_stops = {i for t in ctx.terminators.find_all(words) for i in range(t.start, t.end)}
        cues = []
        for hit in self._cues.find_all(words):
            if hit.tag == _PSEUDO:
                continue
            if any(i in concept_tokens for i in range(hit.start, hit.end)):
                continue          # e.g. the "not" inside "can not breathe"
            category, direction = hit.tag.split(":")
            cat = ctx.categories[category]
            stops = general_stops | {i for t in cat.terminators.find_all(words)
                                     for i in range(t.start, t.end)}
            scope: set[int] = set()
            if direction in (_FORWARD, _BOTH):
                for i in range(hit.end, min(len(words), hit.end + window)):
                    if i in stops:
                        break
                    scope.add(i)
            if direction in (_BACKWARD, _BOTH):
                for i in range(hit.start - 1, max(-1, hit.start - 1 - window), -1):
                    if i in stops:
                        break
                    scope.add(i)
            cues.append(_Cue(category, hit.source, frozenset(scope)))
        return cues

    def _assertion(self, concept: Concept, words: list[str], m: PhraseMatch,
                   cues: list[_Cue]) -> tuple[Assertion, tuple[str, ...]]:
        for ex in concept.exclusions.find_all(words):
            if ex.start < m.end and ex.end > m.start:
                return Assertion.EXCLUDED, (f"exclusion:{ex.source}",)

        applying = [c for c in cues if m.start in c.scope or (m.end - 1) in c.scope]
        modifiers = tuple(f"{c.category}:{c.source}" for c in applying)
        cats = {c.category for c in applying}
        sentence_has_current = any(c.category == "current" for c in cues)

        # Resolution order. Only explicit cues may downgrade; ambiguity -> UNCERTAIN.
        if "negation" in cats:
            return (Assertion.UNCERTAIN if "uncertainty" in cats else Assertion.NEGATED), modifiers
        if "historical" in cats and "current" not in cats:
            return (Assertion.UNCERTAIN if sentence_has_current else Assertion.HISTORICAL), modifiers
        if "other_experiencer" in cats:
            return Assertion.OTHER_EXPERIENCER, modifiers
        if "recent_unclear" in cats and "current" not in cats:
            return Assertion.UNCERTAIN, modifiers
        if "uncertainty" in cats:
            return Assertion.UNCERTAIN, modifiers
        return Assertion.AFFIRMED, modifiers

    def _severity(self, concept: Concept, words: list[str], m: PhraseMatch) -> PhraseMatch | None:
        cfg = self.ruleset.context.severity
        terms: PhraseSet = concept.severity_terms or cfg.terms
        for s in terms.find_all(words):
            if s.start < m.end and s.end > m.start:
                continue                                   # part of the symptom phrase itself
            if s.end <= m.start:
                gap = range(s.end, m.start)
                if m.start - s.start > cfg.window_before:
                    continue
            elif s.start >= m.end:
                gap = range(m.end, s.start)
                if s.start - m.end > cfg.window_after:
                    continue
            else:
                continue
            if any(words[i] in cfg.stop_words for i in gap):
                continue
            if any(w in cfg.negating_words for w in words[max(0, s.start - 2):s.start]):
                continue                                   # "not severe"
            return s
        return None

    # ------------------------------------------------------------------ rules

    def _threshold_met(self, mention: Mention, comp: RuleComponent) -> bool:
        ref = comp.severity_threshold
        if ref is None or mention.quantity is None or mention.quantity.value_c is None:
            return False
        threshold = self.ruleset.thresholds[ref.name]
        if threshold.value is None:
            return False                        # not clinically set: never satisfied
        return _OPS[ref.op](mention.quantity.value_c, threshold.value)

    def _level(self, mention: Mention, comp: RuleComponent, rule: Rule) -> tuple[int, str | None]:
        """(level, clarification reason if the level is partial)."""
        assertion = mention.assertion
        if assertion is Assertion.OTHER_EXPERIENCER:
            # ER-04: a current emergency in another person is treated like the
            # user's own; a past-tense report without a current cue still asks.
            if rule.third_person_policy == "ignore":
                return _NONE, None
            is_current = any(m.startswith("current:") for m in mention.modifiers)
            if rule.third_person_policy == "clarify" or (mention.past_form and not is_current):
                return _PARTIAL, "other_person"
            assertion = Assertion.AFFIRMED
        if assertion is Assertion.AFFIRMED:
            if mention.tier == TIER_CLARIFY:
                return _PARTIAL, "near_symptom"
            severe = mention.severe or self._threshold_met(mention, comp)
            if severe or not comp.requires_severity:
                return _FULL, None
            return _PARTIAL, "severity_unknown"
        if assertion is Assertion.UNCERTAIN:
            temporal = any(m.startswith(("recent_unclear:", "historical:")) for m in mention.modifiers)
            return _PARTIAL, "timing_unclear" if temporal else "uncertain_wording"
        return _NONE, None

    def _evaluate_rule(self, rule: Rule, mentions: list[Mention]) -> RuleOutcome | None:
        evidence, decisive, reasons = [], [], set()
        leaf_level: dict[int, int] = {}
        for comp in rule.components:
            scored = [(*self._level(m, comp, rule), m)
                      for m in mentions if m.concept_id == comp.concept_id]
            best = max((lvl for lvl, _, _ in scored), default=_NONE)
            evidence.extend(m for lvl, _, m in scored if lvl > _NONE and m not in evidence)
            decisive.extend(m for lvl, _, m in scored if lvl == best > _NONE)
            if best == _PARTIAL:
                reasons |= {r for lvl, r, _ in scored if lvl == _PARTIAL and r}
            leaf_level[id(comp)] = best

        def level_of(node) -> int:
            if isinstance(node, RuleComponent):
                return leaf_level[id(node)]
            child_levels = sorted((level_of(c) for c in node.children), reverse=True)
            return child_levels[node.n - 1]          # all_of has n == len(children)

        level = level_of(rule.logic)
        if level == _NONE:
            return None
        checks = []
        for comp in rule.components:
            if comp.severity_threshold:
                t = self.ruleset.thresholds[comp.severity_threshold.name]
                met = any(self._threshold_met(m, comp) for m in mentions if m.concept_id == comp.concept_id)
                checks.append(ThresholdCheck(t.name, t.value, t.approval.status, met))
        others = [m.assertion is Assertion.OTHER_EXPERIENCER for m in decisive]
        experiencer = "other" if all(others) else "mixed" if any(others) else "self"
        status = EvaluationStatus.MATCHED if level == _FULL else EvaluationStatus.NEEDS_CLARIFICATION
        return RuleOutcome(
            rule_id=rule.rule_id,
            rule_version=rule.rule_version,
            warning_sign=rule.warning_sign,
            title=rule.title,
            status=status,
            clinical_approval_status=rule.approval.status,
            urgent_message_id=rule.urgent_message_id,
            clarification_message_id=rule.clarification_message_id,
            evidence=tuple(evidence),
            experiencer=experiencer,
            third_person_urgent_message_id=rule.third_person_urgent_message_id,
            thresholds=tuple(checks),
            clarification_reasons=() if status is EvaluationStatus.MATCHED
            else tuple(r for r in CLARIFICATION_REASONS if r in reasons),
        )


def _words(ps: PhraseSet) -> set[str]:
    return {w for p in ps.phrases for slot in p.slots for w in slot.words}


def _quote(text: str, sentence: list[Token], start: int, end: int) -> str:
    return text[sentence[start].start:sentence[end - 1].end]
