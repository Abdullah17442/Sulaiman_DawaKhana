"""Release gate (ER-14): the gold scenario set must have zero false negatives.

The seed set is ENGINEERING-LABELLED and not yet clinically reviewed
(clinical_reviewer is null on every item).
"""

from pathlib import Path

import pytest

from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.validation import evaluate_gold, load_gold

GOLD_FILES = sorted((Path(__file__).parent / "gold").glob("*.jsonl"))


@pytest.fixture(scope="module")
def report():
    items = [i for f in GOLD_FILES for i in load_gold(f)]
    return evaluate_gold(EmergencySafetyEngine(timeout_seconds=10), items)


def test_gold_files_exist():
    assert GOLD_FILES


def test_no_missed_emergencies_in_gold_set(report):
    missed = [f"{r.item.id}: {' | '.join(r.item.texts)} -> {r.evaluation.status.value}"
              for r in report.false_negatives]
    assert missed == []


def test_no_engine_errors_in_gold_set(report):
    assert report.errors == []


def test_at_least_a_fifth_of_items_are_held_out(report):
    s = report.summary()["bySplit"]
    assert s["heldout"]["total"] / report.summary()["total"] >= 0.2 - 1e-9
