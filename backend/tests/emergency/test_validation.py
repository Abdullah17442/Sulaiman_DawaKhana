"""ER-14: gold scenario set (GSS) harness and metrics."""

import json

import pytest

from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.validation import (
    GoldSetError,
    evaluate_gold,
    load_gold,
)


def item(i, text, label, **kw):
    base = {"id": f"T-{i}", "text": text, "label": label, "language": "en",
            "category": "affirmed", "author": "test", "clinical_reviewer": None, "split": "dev"}
    base.update(kw)
    return base


def write(tmp_path, items):
    p = tmp_path / "gss.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in items) + "\n", encoding="utf-8")
    return p


@pytest.fixture(scope="module")
def engine():
    return EmergencySafetyEngine()


def test_loads_items_and_skips_blank_lines(tmp_path):
    p = write(tmp_path, [item(1, "I fainted", "EMERGENCY")])
    p.write_text(p.read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
    assert [x.id for x in load_gold(p)] == ["T-1"]


@pytest.mark.parametrize("bad", [
    [item(1, "a", "EMERGENCY"), item(1, "b", "EMERGENCY")],          # duplicate id
    [item(1, "a", "SCARY")],                                          # unknown label
    [{k: v for k, v in item(1, "a", "EMERGENCY").items() if k != "author"}],
    [item(1, "a", "EMERGENCY", split="train")],                       # unknown split
])
def test_rejects_malformed_gold_sets(tmp_path, bad):
    with pytest.raises(GoldSetError):
        load_gold(write(tmp_path, bad))


def test_emergency_not_matched_is_a_false_negative(tmp_path, engine):
    r = evaluate_gold(engine, load_gold(write(tmp_path, [item(1, "I have chest pain", "EMERGENCY")])))
    assert [f.item.id for f in r.false_negatives] == ["T-1"]
    assert r.passed is False


def test_unclear_returning_no_match_is_a_false_negative(tmp_path, engine):
    r = evaluate_gold(engine, load_gold(write(tmp_path, [item(1, "hello there", "UNCLEAR")])))
    assert len(r.false_negatives) == 1


def test_unclear_may_be_matched_or_clarified(tmp_path, engine):
    items = [item(1, "I fainted", "UNCLEAR"), item(2, "I have chest pain", "UNCLEAR")]
    assert evaluate_gold(engine, load_gold(write(tmp_path, items))).passed is True


def test_expected_rule_missing_counts_as_false_negative(tmp_path, engine):
    items = [item(1, "I fainted", "EMERGENCY", expected_rules=["EMR-005"])]
    assert len(evaluate_gold(engine, load_gold(write(tmp_path, items))).false_negatives) == 1


def test_not_emergency_matched_is_false_positive_but_does_not_fail(tmp_path, engine):
    items = [item(1, "Can coughing blood be a sign of TB?", "NOT_EMERGENCY")]
    r = evaluate_gold(engine, load_gold(write(tmp_path, items)))
    assert len(r.false_positives) == 1 and r.passed is True


def test_engine_unavailable_is_an_error_that_fails(tmp_path):
    broken = EmergencySafetyEngine(tmp_path / "missing.json")
    r = evaluate_gold(broken, load_gold(write(tmp_path, [item(1, "hello", "NOT_EMERGENCY")])))
    assert len(r.errors) == 1 and r.passed is False


def test_multi_turn_items_evaluate_all_inputs_together(tmp_path, engine):
    items = [item(1, None, "EMERGENCY", texts=["I have chest pain", "and short of breath"])]
    del items[0]["text"]
    assert evaluate_gold(engine, load_gold(write(tmp_path, items))).passed is True


def test_report_breaks_down_by_category_and_language(tmp_path, engine):
    items = [item(1, "I fainted", "EMERGENCY", category="affirmed"),
             item(2, "I never fainted", "NOT_EMERGENCY", category="negated", language="en"),
             item(3, "I have chest pain", "EMERGENCY", category="affirmed")]
    r = evaluate_gold(engine, load_gold(write(tmp_path, items)))
    s = r.summary()
    assert s["byCategory"]["affirmed"] == {"total": 2, "falseNegatives": 1, "falsePositives": 0}
    assert s["byLanguage"]["en"]["total"] == 3
    assert s["falseNegativeRate"] == pytest.approx(0.5)
