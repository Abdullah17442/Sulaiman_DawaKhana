"""ER-01: numeric temperature extraction and named clinical thresholds.

No clinical threshold value is shipped: T_fever_very_high is null until a
clinician sets it. Tests that need a value set it in a fixture only.
"""

import json

import pytest

from generaldoctor.safety.emergency.audit import InMemoryAuditSink
from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.matcher import RawTextMatcher
from generaldoctor.safety.emergency.models import EvaluationStatus as S, SafetyInput
from generaldoctor.safety.emergency.quantities import extract_temperatures
from generaldoctor.safety.emergency.rules import (
    DEFAULT_RULES_PATH,
    RuleConfigError,
    load_ruleset,
    parse_ruleset,
)
from generaldoctor.safety.emergency.text import tokenize

from .conftest import ids


def temps(text):
    words = [t.norm for s in tokenize(text) for t in s]
    return [round(q.value_c, 2) if q.value_c is not None else None
            for q in extract_temperatures(words, load_ruleset().context.unitless_temperature_ranges)]


@pytest.mark.parametrize("text, celsius", [
    ("104", 40.0), ("104F", 40.0), ("104 F", 40.0), ("104°F", 40.0), ("104 degrees", 40.0),
    ("104 degrees fahrenheit", 40.0), ("100.4 F", 38.0), ("102.5", 39.17), ("40", 40.0),
    ("40C", 40.0), ("40.2 C", 40.2), ("40.2°C", 40.2), ("39.8", 39.8), ("38 celsius", 38.0),
    ("37.5 centigrade", 37.5), ("۱۰۴", 40.0), ("١٠٤ f", 40.0), ("۳۹٫۵", 39.5), ("39 deg c", 39.0),
    ("41 degree", 41.0),
])
def test_parses_temperature_formats_to_celsius(text, celsius):
    result = temps(text)
    assert result and result[0] == pytest.approx(celsius, abs=0.05)


@pytest.mark.parametrize("text", ["250", "5", "1000 F"])
def test_implausible_values_are_not_treated_as_temperatures(text):
    assert all(v is None for v in temps(text))


@pytest.fixture
def raw():
    return json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))


def matcher_with_threshold(raw, value):
    raw["thresholds"]["T_fever_very_high"]["value"] = value
    return RawTextMatcher(parse_ruleset(raw))


def test_shipped_threshold_is_unset_and_draft():
    t = load_ruleset().thresholds["T_fever_very_high"]
    assert t.value is None and t.approval.status == "draft"


def test_fever_number_above_threshold_with_confusion_matches_emr_008(raw):
    report = matcher_with_threshold(raw, 40.0).evaluate(
        [SafetyInput("I have a fever of 104 and I am confused")])
    assert "EMR-008" in ids(report.matched)
    fever = next(m for o in report.matched if o.rule_id == "EMR-008" for m in o.evidence
                 if m.concept_id == "fever")
    assert fever.quantity.value_c == pytest.approx(40.0)
    assert fever.quantity.raw_text == "104"


def test_fever_number_below_threshold_asks(raw):
    report = matcher_with_threshold(raw, 40.0).evaluate(
        [SafetyInput("I have a fever of 101 and I am confused")])
    assert "EMR-008" in ids(report.clarifications)


def test_unset_threshold_asks_and_never_returns_no_match(evaluate):
    report = evaluate("I have a fever of 104 and I am confused")
    assert "EMR-008" in ids(report.clarifications)
    assert report.status is not S.NO_MATCH


def test_audit_records_value_unit_and_threshold(raw, tmp_path):
    raw["thresholds"]["T_fever_very_high"]["value"] = 40.0
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    sink = InMemoryAuditSink()
    EmergencySafetyEngine(p, audit_sink=sink).evaluate("temp 104F and confused")
    rule = next(r for r in sink.records[0]["matchedRules"] if r["ruleId"] == "EMR-008")
    q = next(e["quantity"] for e in rule["evidence"] if e["concept"] == "fever")
    assert q == {"rawText": "104F", "unit": "F", "unitInferred": False, "valueC": 40.0}
    assert rule["thresholds"] == [{"name": "T_fever_very_high", "value": 40.0, "approvalStatus": "draft",
                                   "met": True}]


def test_threshold_reference_to_unknown_name_is_invalid(raw):
    for r in raw["rules"]:
        for c in r["logic"]["all_of"]:
            if "severity_threshold" in c:
                c["severity_threshold"]["threshold"] = "T_missing"
    with pytest.raises(RuleConfigError):
        parse_ruleset(raw)


def test_approved_threshold_needs_named_approver(raw):
    raw["thresholds"]["T_fever_very_high"]["clinical_approval"]["status"] = "approved"
    with pytest.raises(RuleConfigError):
        parse_ruleset(raw)
