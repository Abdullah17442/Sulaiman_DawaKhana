"""Loading and strict validation of the versioned emergency rule configuration.

Any problem with the configuration raises RuleConfigError with a machine
readable `reason`. The engine treats every such error as "engine
unavailable" (fail closed) - never as "no emergency".
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from .contacts import SERVICES_PLACEHOLDER
from .phrases import PhraseSet, PhraseSyntaxError, compile_phrase
from .text import fold

DEFAULT_RULES_PATH = Path(__file__).with_name("config") / "emergency_rules.json"
SUPPORTED_SCHEMA_VERSIONS = frozenset({1})

# PRD section 6.5. The engine refuses to run unless every sign is covered by
# an active (non-retired) rule.
REQUIRED_WARNING_SIGNS: tuple[str, ...] = (
    "severe_chest_pain",
    "severe_breathing_difficulty",
    "fainting",
    "confusion",
    "coughing_blood",
    "severe_weakness_or_numbness",
    "severe_bleeding",
    "very_high_fever_with_confusion",
    "severe_dehydration",
    "chest_pain_with_shortness_of_breath",
)
CONTEXT_CATEGORIES: tuple[str, ...] = (
    "negation",
    "historical",
    "recent_unclear",
    "current",
    "other_experiencer",
    "uncertainty",
)
APPROVAL_STATUSES = frozenset({"draft", "approved", "retired"})
THRESHOLD_OPS = frozenset({">=", ">", "<=", "<"})
# ER-11: why a rule needs clarification, most specific first.
CLARIFICATION_REASONS: tuple[str, ...] = (
    "timing_unclear", "other_person", "uncertain_wording", "near_symptom", "severity_unknown")
SYMPTOM_PLACEHOLDER = "{symptom}"
_ALLOWED_PLACEHOLDERS = frozenset({SYMPTOM_PLACEHOLDER, SERVICES_PLACEHOLDER})
_PLACEHOLDER_RE = re.compile(r"\{[^{}]*\}")
QUANTITY_KINDS = frozenset({"temperature"})
# ER-04: how a rule treats mentions about another person.
THIRD_PERSON_POLICIES = frozenset({"match_if_current", "clarify", "ignore"})
MESSAGE_KINDS = frozenset({"urgent", "clarification"})
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")


class RuleConfigError(Exception):
    """The rule configuration is missing, unreadable, corrupt or invalid."""

    def __init__(self, reason: str, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


@dataclass(frozen=True)
class Approval:
    status: str
    approved_by: str | None
    approved_at: str | None


@dataclass(frozen=True)
class ContextCategory:
    name: str
    forward: PhraseSet
    backward: PhraseSet
    bidirectional: PhraseSet
    terminators: PhraseSet


@dataclass(frozen=True)
class SeverityConfig:
    terms: PhraseSet
    negating_words: frozenset[str]
    window_before: int
    window_after: int
    stop_words: frozenset[str]


@dataclass(frozen=True)
class ContextLexicon:
    scope_window_tokens: int
    terminators: PhraseSet
    pseudo_triggers: PhraseSet
    categories: Mapping[str, ContextCategory]
    severity: SeverityConfig
    past_event_words: frozenset[str] = frozenset()
    past_event_window: int = 0
    unitless_temperature_ranges: Mapping[str, tuple[float, float]] = field(default_factory=dict)


# Tags used on a concept's combined PhraseSet.
TIER_PLAIN = "plain"
TIER_SEVERE = "severe"
TIER_CLARIFY = "clarify"


@dataclass(frozen=True)
class Concept:
    concept_id: str
    label: str
    mentions: PhraseSet          # tagged plain / severe / clarify
    exclusions: PhraseSet
    severity_terms: PhraseSet | None   # overrides the generic severity terms
    quantity: "QuantitySpec | None" = None


@dataclass(frozen=True)
class QuantitySpec:
    kind: str
    window_before: int
    window_after: int


@dataclass(frozen=True)
class ThresholdRef:
    op: str
    name: str


@dataclass(frozen=True)
class Threshold:
    """A named clinical threshold. value stays None until clinically set (ER-01)."""

    name: str
    quantity: str
    value: float | None
    description: str
    approval: Approval


@dataclass(frozen=True)
class RuleComponent:
    concept_id: str
    requires_severity: bool
    severity_threshold: ThresholdRef | None = None


@dataclass(frozen=True)
class LogicGroup:
    """all_of: every child; any_n_of: at least n children (ER-10)."""

    kind: str
    n: int
    children: tuple["RuleComponent | LogicGroup", ...]


@dataclass(frozen=True)
class Rule:
    rule_id: str
    rule_version: str
    priority: int
    warning_sign: str
    prd_reference: str
    title: str
    logic: RuleComponent | LogicGroup
    urgent_message_id: str
    clarification_message_id: str
    approval: Approval
    third_person_policy: str = "clarify"
    third_person_urgent_message_id: str | None = None
    clarification_label: str | None = None

    @property
    def components(self) -> tuple[RuleComponent, ...]:
        """All concept leaves of the logic tree, depth first."""
        out: list[RuleComponent] = []

        def walk(node) -> None:
            if isinstance(node, RuleComponent):
                out.append(node)
            else:
                for child in node.children:
                    walk(child)

        walk(self.logic)
        return tuple(out)


@dataclass(frozen=True)
class Message:
    message_id: str
    kind: str
    text: str
    approval: Approval


@dataclass(frozen=True)
class RuleSet:
    ruleset_id: str
    version: str
    schema_version: int
    approval: Approval
    context: ContextLexicon
    concepts: Mapping[str, Concept]
    rules: tuple[Rule, ...]          # active rules only, in priority order
    messages: Mapping[str, Message]
    sha256: str
    spelling_variants: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    thresholds: Mapping[str, Threshold] = field(default_factory=dict)
    clarification_templates: Mapping[str, str] = field(default_factory=dict)   # reason -> message id


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------

def load_ruleset(path: Path | str | None = None) -> RuleSet:
    p = Path(path) if path is not None else DEFAULT_RULES_PATH
    try:
        raw_bytes = p.read_bytes()
    except FileNotFoundError:
        raise RuleConfigError("config_missing", f"rule file not found: {p}") from None
    except OSError as e:
        raise RuleConfigError("config_unreadable", f"cannot read {p}: {e}") from None
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise RuleConfigError("config_corrupt", f"cannot parse {p}: {e}") from None
    return parse_ruleset(data, sha256=hashlib.sha256(raw_bytes).hexdigest())


def parse_ruleset(data: Any, *, sha256: str | None = None) -> RuleSet:
    try:
        return _parse(data, sha256)
    except RuleConfigError:
        raise
    except PhraseSyntaxError as e:
        raise RuleConfigError("config_invalid", str(e)) from None
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        raise RuleConfigError("config_invalid", f"{type(e).__name__}: {e}") from None


# --------------------------------------------------------------------------
# Validation helpers
# --------------------------------------------------------------------------

def _invalid(detail: str) -> RuleConfigError:
    return RuleConfigError("config_invalid", detail)


def _obj(value: Any, where: str) -> dict:
    if not isinstance(value, dict):
        raise _invalid(f"{where} must be an object")
    return value


def _str(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _invalid(f"{where} must be a non-empty string")
    return value


def _int(value: Any, where: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise _invalid(f"{where} must be an integer >= {minimum}")
    return value


def _phrases(value: Any, where: str, *, allow_empty: bool = True) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise _invalid(f"{where} must be a list of strings")
    if not allow_empty and not value:
        raise _invalid(f"{where} must not be empty")
    return value


def _approval(value: Any, where: str) -> Approval:
    v = _obj(value, where)
    status = v.get("status")
    if status not in APPROVAL_STATUSES:
        raise _invalid(f"{where}.status must be one of {sorted(APPROVAL_STATUSES)}")
    by, at = v.get("approved_by"), v.get("approved_at")
    if status == "approved":
        if not isinstance(by, str) or not by.strip():
            raise _invalid(f"{where}: approved requires a named approver")
        if not isinstance(at, str) or not _ISO_DATE_RE.match(at):
            raise _invalid(f"{where}: approved requires an ISO approval date")
    return Approval(status, by, at)


def _parse(data: Any, sha256: str | None) -> RuleSet:
    d = _obj(data, "rule configuration")
    schema_version = d.get("schema_version")
    if schema_version not in SUPPORTED_SCHEMA_VERSIONS:
        raise _invalid(f"unsupported schema_version {schema_version!r}")
    ruleset_id = _str(d.get("ruleset_id"), "ruleset_id")
    version = _str(d.get("ruleset_version"), "ruleset_version")
    approval = _approval(d.get("clinical_approval"), "clinical_approval")

    context = _parse_context(_obj(d.get("context"), "context"))
    concepts = _parse_concepts(_obj(d.get("concepts"), "concepts"))
    variants = _parse_spelling_variants(_obj(d.get("normalization", {}), "normalization"),
                                        context, concepts)
    messages = _parse_messages(_obj(d.get("messages"), "messages"))
    thresholds = _parse_thresholds(_obj(d.get("thresholds", {}), "thresholds"))
    rules = _parse_rules(d.get("rules"), concepts, messages, thresholds)
    templates = _parse_templates(_obj(d.get("clarification_templates", {}), "clarification_templates"),
                                 messages)
    if templates:
        unlabelled = [r.rule_id for r in rules if not r.clarification_label]
        if unlabelled:
            raise _invalid(f"rules need clarification_label for templates: {unlabelled}")

    active = tuple(sorted((r for r in rules if r.approval.status != "retired"),
                          key=lambda r: (r.priority, r.rule_id)))
    missing = set(REQUIRED_WARNING_SIGNS) - {r.warning_sign for r in active}
    if missing:
        raise RuleConfigError("config_incomplete",
                              f"no active rule for warning signs: {sorted(missing)}")

    if approval.status == "approved":
        used_msgs = {m for r in active for m in (r.urgent_message_id, r.clarification_message_id,
                                                  r.third_person_urgent_message_id) if m}
        used_msgs |= set(templates.values())
        unapproved = [r.rule_id for r in active if r.approval.status != "approved"]
        unapproved += [m for m in sorted(used_msgs) if messages[m].approval.status != "approved"]
        used_thresholds = {c.severity_threshold.name for r in active for c in r.components
                           if c.severity_threshold}
        unapproved += [t for t in sorted(used_thresholds)
                       if thresholds[t].approval.status != "approved" or thresholds[t].value is None]
        if unapproved:
            raise _invalid(f"ruleset marked approved but these are not: {unapproved}")

    if sha256 is None:
        sha256 = hashlib.sha256(
            json.dumps(d, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return RuleSet(ruleset_id, version, schema_version, approval, context,
                   concepts, active, messages, sha256, variants, thresholds, templates)


def _parse_context(c: dict) -> ContextLexicon:
    cats_raw = _obj(c.get("categories"), "context.categories")
    categories = {}
    for name in CONTEXT_CATEGORIES:
        if name not in cats_raw:
            raise _invalid(f"context.categories.{name} is required")
        cr = _obj(cats_raw[name], f"context.categories.{name}")
        where = f"context.categories.{name}"
        categories[name] = ContextCategory(
            name,
            PhraseSet(_phrases(cr.get("forward", []), f"{where}.forward")),
            PhraseSet(_phrases(cr.get("backward", []), f"{where}.backward")),
            PhraseSet(_phrases(cr.get("bidirectional", []), f"{where}.bidirectional")),
            PhraseSet(_phrases(cr.get("terminators", []), f"{where}.terminators")),
        )
        if not (len(categories[name].forward) + len(categories[name].backward)
                + len(categories[name].bidirectional)):
            raise _invalid(f"{where} has no trigger phrases")
    sev = _obj(c.get("severity"), "context.severity")
    severity = SeverityConfig(
        terms=PhraseSet(_phrases(sev.get("terms"), "context.severity.terms", allow_empty=False)),
        negating_words=frozenset(_phrases(sev.get("negating_words"), "context.severity.negating_words")),
        window_before=_int(sev.get("window_before"), "context.severity.window_before", 1),
        window_after=_int(sev.get("window_after"), "context.severity.window_after", 0),
        stop_words=frozenset(_phrases(sev.get("stop_words"), "context.severity.stop_words")),
    )
    past = _obj(c.get("past_event", {"words": [], "window_before": 0}), "context.past_event")
    ranges_raw = _obj(_obj(c.get("temperature_units", {"unitless_ranges": {}}), "context.temperature_units")
                      .get("unitless_ranges", {}), "context.temperature_units.unitless_ranges")
    ranges = {}
    for unit, bounds in ranges_raw.items():
        if unit not in ("C", "F") or not (isinstance(bounds, list) and len(bounds) == 2
                                          and all(isinstance(b, (int, float)) for b in bounds)
                                          and bounds[0] < bounds[1]):
            raise _invalid(f"context.temperature_units.unitless_ranges.{unit} must be [low, high]")
        ranges[unit] = (float(bounds[0]), float(bounds[1]))
    return ContextLexicon(
        unitless_temperature_ranges=ranges,
        past_event_words=frozenset(fold(w) for w in _phrases(past.get("words"), "context.past_event.words")),
        past_event_window=_int(past.get("window_before"), "context.past_event.window_before", 0),
        scope_window_tokens=_int(c.get("scope_window_tokens"), "context.scope_window_tokens", 1),
        terminators=PhraseSet(_phrases(c.get("terminators"), "context.terminators")),
        pseudo_triggers=PhraseSet(_phrases(c.get("pseudo_triggers", []), "context.pseudo_triggers")),
        categories=categories,
        severity=severity,
    )


def _parse_concepts(raw: dict) -> dict[str, Concept]:
    if not raw:
        raise _invalid("concepts must not be empty")
    concepts = {}
    for cid, cr in raw.items():
        where = f"concepts.{cid}"
        cr = _obj(cr, where)
        plain = _phrases(cr.get("phrases"), f"{where}.phrases", allow_empty=False)
        severe = _phrases(cr.get("severe_phrases", []), f"{where}.severe_phrases")
        clarify = _phrases(cr.get("clarify_phrases", []), f"{where}.clarify_phrases")
        tagged = ([(p, TIER_PLAIN) for p in plain] + [(p, TIER_SEVERE) for p in severe]
                  + [(p, TIER_CLARIFY) for p in clarify])
        sev_terms = cr.get("severity_terms")
        quantity = None
        if "quantity" in cr:
            qr = _obj(cr["quantity"], f"{where}.quantity")
            if qr.get("kind") not in QUANTITY_KINDS:
                raise _invalid(f"{where}.quantity.kind must be one of {sorted(QUANTITY_KINDS)}")
            quantity = QuantitySpec(qr["kind"], _int(qr.get("window_before"), f"{where}.quantity.window_before"),
                                    _int(qr.get("window_after"), f"{where}.quantity.window_after"))
        concepts[cid] = Concept(
            concept_id=cid,
            label=_str(cr.get("label"), f"{where}.label"),
            mentions=PhraseSet(tagged),
            exclusions=PhraseSet(_phrases(cr.get("exclusion_phrases", []), f"{where}.exclusion_phrases")),
            severity_terms=None if sev_terms is None else PhraseSet(
                _phrases(sev_terms, f"{where}.severity_terms", allow_empty=False)),
            quantity=quantity,
        )
    return concepts


def _parse_messages(raw: dict) -> dict[str, Message]:
    messages = {}
    for mid, mr in raw.items():
        where = f"messages.{mid}"
        mr = _obj(mr, where)
        kind = mr.get("kind")
        if kind not in MESSAGE_KINDS:
            raise _invalid(f"{where}.kind must be one of {sorted(MESSAGE_KINDS)}")
        text = _str(mr.get("text"), f"{where}.text").strip()
        unknown = set(_PLACEHOLDER_RE.findall(text)) - _ALLOWED_PLACEHOLDERS
        if unknown or _PLACEHOLDER_RE.sub("", text).count("{") or _PLACEHOLDER_RE.sub("", text).count("}"):
            raise _invalid(f"{where}.text has unknown or malformed placeholders: {sorted(unknown)}")
        messages[mid] = Message(mid, kind, text,
                                _approval(mr.get("clinical_approval"), f"{where}.clinical_approval"))
    return messages


def _parse_templates(raw: dict, messages: dict[str, Message]) -> dict[str, str]:
    out = {}
    for reason, mid in raw.items():
        where = f"clarification_templates.{reason}"
        if reason not in CLARIFICATION_REASONS:
            raise _invalid(f"{where}: unknown reason (expected one of {list(CLARIFICATION_REASONS)})")
        if mid not in messages or messages[mid].kind != "clarification":
            raise _invalid(f"{where}: {mid!r} is not a clarification message")
        if SYMPTOM_PLACEHOLDER not in messages[mid].text:
            raise _invalid(f"{where}: message {mid!r} must contain {SYMPTOM_PLACEHOLDER}")
        out[reason] = mid
    return out


def _parse_thresholds(raw: dict) -> dict[str, Threshold]:
    out = {}
    for name, tr in raw.items():
        where = f"thresholds.{name}"
        tr = _obj(tr, where)
        value = tr.get("value")
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
            raise _invalid(f"{where}.value must be a number or null")
        approval = _approval(tr.get("clinical_approval"), f"{where}.clinical_approval")
        if approval.status == "approved" and value is None:
            raise _invalid(f"{where}: an approved threshold needs a value")
        out[name] = Threshold(name, _str(tr.get("quantity"), f"{where}.quantity"),
                              None if value is None else float(value),
                              _str(tr.get("description"), f"{where}.description"), approval)
    return out


def _parse_logic(node: Any, where: str, concepts: dict, thresholds: dict) -> RuleComponent | LogicGroup:
    node = _obj(node, where)
    if "concept" in node:
        cid = node.get("concept")
        if cid not in concepts:
            raise _invalid(f"{where} references unknown concept {cid!r}")
        req = node.get("requires_severity")
        if not isinstance(req, bool):
            raise _invalid(f"{where}.requires_severity must be boolean")
        ref = None
        if "severity_threshold" in node:
            st = _obj(node["severity_threshold"], f"{where}.severity_threshold")
            if st.get("op") not in THRESHOLD_OPS:
                raise _invalid(f"{where}: severity_threshold.op must be one of {sorted(THRESHOLD_OPS)}")
            if st.get("threshold") not in thresholds:
                raise _invalid(f"{where}: unknown threshold {st.get('threshold')!r}")
            if concepts[cid].quantity is None:
                raise _invalid(f"{where}: concept {cid!r} has no quantity to compare")
            ref = ThresholdRef(st["op"], st["threshold"])
        return RuleComponent(cid, req, ref)
    keys = set(node) & {"all_of", "any_n_of"}
    if len(keys) != 1 or len(node) != 1:
        raise _invalid(f"{where} must be exactly one of: concept, all_of, any_n_of")
    if "all_of" in node:
        children_raw, n, kind = node["all_of"], None, "all_of"
    else:
        spec = _obj(node["any_n_of"], f"{where}.any_n_of")
        children_raw, kind = spec.get("of"), "any_n_of"
        n = _int(spec.get("n"), f"{where}.any_n_of.n", 1)
    if not isinstance(children_raw, list) or not children_raw:
        raise _invalid(f"{where}.{kind} must be a non-empty list")
    children = tuple(_parse_logic(c, f"{where}.{kind}[{i}]", concepts, thresholds)
                     for i, c in enumerate(children_raw))
    if n is None:
        n = len(children)
    if n > len(children):
        raise _invalid(f"{where}.any_n_of.n ({n}) exceeds the number of options ({len(children)})")
    return LogicGroup(kind, n, children)


def _parse_rules(raw: Any, concepts: dict, messages: dict, thresholds: dict) -> list[Rule]:
    if not isinstance(raw, list) or not raw:
        raise _invalid("rules must be a non-empty list")
    rules, seen = [], set()
    for i, rr in enumerate(raw):
        where = f"rules[{i}]"
        rr = _obj(rr, where)
        rule_id = _str(rr.get("rule_id"), f"{where}.rule_id")
        if rule_id in seen:
            raise _invalid(f"duplicate rule_id {rule_id}")
        seen.add(rule_id)
        logic = _obj(rr.get("logic"), f"{where}.logic")
        if "concept" in logic:
            raise _invalid(f"{where}.logic must be a group (all_of / any_n_of)")
        tree = _parse_logic(logic, f"{where}.logic", concepts, thresholds)
        urgent = rr.get("urgent_message_id")
        clarify = rr.get("clarification_message_id")
        if urgent not in messages or messages[urgent].kind != "urgent":
            raise _invalid(f"{where}.urgent_message_id {urgent!r} is not an urgent message")
        if clarify not in messages or messages[clarify].kind != "clarification":
            raise _invalid(f"{where}.clarification_message_id {clarify!r} is not a clarification message")
        policy = rr.get("third_person_policy", "clarify")
        if policy not in THIRD_PERSON_POLICIES:
            raise _invalid(f"{where}.third_person_policy must be one of {sorted(THIRD_PERSON_POLICIES)}")
        third = rr.get("third_person_urgent_message_id")
        if third is not None and (third not in messages or messages[third].kind != "urgent"):
            raise _invalid(f"{where}.third_person_urgent_message_id {third!r} is not an urgent message")
        if policy == "match_if_current" and third is None:
            raise _invalid(f"{where}: match_if_current needs a third_person_urgent_message_id")
        rules.append(Rule(
            rule_id=rule_id,
            rule_version=_str(rr.get("rule_version"), f"{where}.rule_version"),
            priority=_int(rr.get("priority"), f"{where}.priority"),
            warning_sign=_str(rr.get("warning_sign"), f"{where}.warning_sign"),
            prd_reference=_str(rr.get("prd_reference"), f"{where}.prd_reference"),
            title=_str(rr.get("title"), f"{where}.title"),
            logic=tree,
            urgent_message_id=urgent,
            clarification_message_id=clarify,
            approval=_approval(rr.get("clinical_approval"), f"{where}.clinical_approval"),
            third_person_policy=policy,
            third_person_urgent_message_id=third,
            clarification_label=rr.get("clarification_label"),
        ))
    return rules


def _words_of(ps: PhraseSet) -> set[str]:
    return {w for phrase in ps.phrases for slot in phrase.slots for w in slot.words}


def _parse_spelling_variants(norm: dict, context: ContextLexicon,
                             concepts: dict[str, Concept]) -> dict[str, tuple[str, ...]]:
    """Explicit misspelling -> correct spelling map.

    Safety constraints (ER-02, AC-02.5): a variant may neither rewrite nor
    produce a negation/time/experiencer/uncertainty cue word, so typo
    handling can never create or remove a negation. It also may not rewrite
    a word that the symptom dictionaries already use correctly.
    """
    raw = _obj(norm.get("spelling_variants", {}), "normalization.spelling_variants")
    cue_words = _words_of(context.terminators) | _words_of(context.pseudo_triggers)
    cue_words |= set(context.severity.negating_words)
    for cat in context.categories.values():
        for ps in (cat.forward, cat.backward, cat.bidirectional, cat.terminators):
            cue_words |= _words_of(ps)
    concept_words = set()
    for c in concepts.values():
        concept_words |= _words_of(c.mentions) | _words_of(c.exclusions)
    variants: dict[str, tuple[str, ...]] = {}
    for key, value in raw.items():
        where = f"normalization.spelling_variants[{key!r}]"
        _str(value, where)
        k = fold(key)
        compile_phrase(k)                       # one valid word
        if len(k.split()) != 1:
            raise _invalid(f"{where}: key must be a single word")
        words = tuple(fold(w) for w in value.split())
        compile_phrase(" ".join(words))
        if k in cue_words or any(w in cue_words for w in words):
            raise _invalid(f"{where}: may not rewrite or produce a context cue word")
        if k in concept_words:
            raise _invalid(f"{where}: {k!r} is already a correctly used dictionary word")
        variants[k] = words
    return variants
