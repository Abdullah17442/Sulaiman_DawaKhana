"""Gold scenario set (GSS) evaluation for the emergency engine (ER-14).

GSS file: JSON Lines, one labelled scenario per line:

    {"id": "GSS-0001", "text": "I fainted", "label": "EMERGENCY",
     "expected_rules": ["EMR-003"], "language": "en", "category": "affirmed",
     "author": "...", "clinical_reviewer": null, "split": "dev"}

Use "texts": [...] instead of "text" for multi-turn scenarios.

Labels
    EMERGENCY      must return matched (and include expected_rules, if given)
    UNCLEAR        must return matched or needs_clarification, never no_match
    NOT_EMERGENCY  should return no_match; matched counts as a false positive

Release gate: no false negatives and no engine errors. False positives and
unnecessary clarifications are reported but do not fail the gate.

Run:  python -m generaldoctor.safety.emergency.validation path/to/gss.jsonl
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import EmergencyEvaluation, EvaluationStatus, InputSource, SafetyInput

LABELS = frozenset({"EMERGENCY", "UNCLEAR", "NOT_EMERGENCY"})
SPLITS = frozenset({"dev", "heldout"})
REQUIRED_FIELDS = ("id", "label", "language", "category", "author", "split")


class GoldSetError(ValueError):
    """The gold scenario file is malformed."""


@dataclass(frozen=True)
class GoldItem:
    id: str
    texts: tuple[str, ...]
    label: str
    language: str
    category: str
    author: str
    split: str
    expected_rules: tuple[str, ...] = ()
    clinical_reviewer: str | None = None
    notes: str | None = None


@dataclass(frozen=True)
class ItemResult:
    item: GoldItem
    evaluation: EmergencyEvaluation
    outcome: str          # pass / false_negative / false_positive / clarified / error


@dataclass
class GoldReport:
    results: list[ItemResult] = field(default_factory=list)

    def _with(self, outcome: str) -> list[ItemResult]:
        return [r for r in self.results if r.outcome == outcome]

    @property
    def false_negatives(self) -> list[ItemResult]:
        return self._with("false_negative")

    @property
    def false_positives(self) -> list[ItemResult]:
        return self._with("false_positive")

    @property
    def errors(self) -> list[ItemResult]:
        return self._with("error")

    @property
    def passed(self) -> bool:
        return not self.false_negatives and not self.errors

    def summary(self) -> dict[str, Any]:
        positives = [r for r in self.results if r.item.label != "NOT_EMERGENCY"]
        negatives = [r for r in self.results if r.item.label == "NOT_EMERGENCY"]

        def breakdown(key) -> dict:
            out: dict[str, dict[str, int]] = defaultdict(
                lambda: {"total": 0, "falseNegatives": 0, "falsePositives": 0})
            for r in self.results:
                b = out[key(r.item)]
                b["total"] += 1
                b["falseNegatives"] += r.outcome == "false_negative"
                b["falsePositives"] += r.outcome == "false_positive"
            return dict(out)

        return {
            "total": len(self.results),
            "passed": self.passed,
            "falseNegatives": len(self.false_negatives),
            "falsePositives": len(self.false_positives),
            "errors": len(self.errors),
            "unnecessaryClarifications": len(self._with("clarified")),
            "falseNegativeRate": len(self.false_negatives) / len(positives) if positives else 0.0,
            "falsePositiveRate": len(self.false_positives) / len(negatives) if negatives else 0.0,
            "byCategory": breakdown(lambda i: i.category),
            "byLanguage": breakdown(lambda i: i.language),
            "bySplit": breakdown(lambda i: i.split),
            "unreviewedItems": sum(1 for r in self.results if not r.item.clinical_reviewer),
        }


def load_gold(path: Path | str) -> list[GoldItem]:
    items: list[GoldItem] = []
    seen: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as e:
                raise GoldSetError(f"line {line_no}: invalid JSON: {e}") from None
            items.append(_parse_item(raw, line_no, seen))
    return items


def _parse_item(raw: Any, line_no: int, seen: set[str]) -> GoldItem:
    where = f"line {line_no}"
    if not isinstance(raw, dict):
        raise GoldSetError(f"{where}: item must be an object")
    for key in REQUIRED_FIELDS:
        if not isinstance(raw.get(key), str) or not raw[key].strip():
            raise GoldSetError(f"{where}: missing or empty {key!r}")
    if raw["id"] in seen:
        raise GoldSetError(f"{where}: duplicate id {raw['id']!r}")
    seen.add(raw["id"])
    if raw["label"] not in LABELS:
        raise GoldSetError(f"{where}: label must be one of {sorted(LABELS)}")
    if raw["split"] not in SPLITS:
        raise GoldSetError(f"{where}: split must be one of {sorted(SPLITS)}")
    if "texts" in raw:
        texts = raw["texts"]
        if not isinstance(texts, list) or not texts or not all(isinstance(t, str) for t in texts):
            raise GoldSetError(f"{where}: texts must be a non-empty list of strings")
    elif isinstance(raw.get("text"), str):
        texts = [raw["text"]]
    else:
        raise GoldSetError(f"{where}: needs 'text' or 'texts'")
    expected = raw.get("expected_rules", [])
    if not isinstance(expected, list) or not all(isinstance(r, str) for r in expected):
        raise GoldSetError(f"{where}: expected_rules must be a list of rule ids")
    return GoldItem(
        id=raw["id"], texts=tuple(texts), label=raw["label"], language=raw["language"],
        category=raw["category"], author=raw["author"], split=raw["split"],
        expected_rules=tuple(expected), clinical_reviewer=raw.get("clinical_reviewer"),
        notes=raw.get("notes"),
    )


def _outcome(item: GoldItem, ev: EmergencyEvaluation) -> str:
    s = ev.status
    if s is EvaluationStatus.ENGINE_UNAVAILABLE:
        return "error"
    if item.label == "EMERGENCY":
        matched = {r.rule_id for r in ev.matched_rules}
        if s is not EvaluationStatus.MATCHED or not set(item.expected_rules) <= matched:
            return "false_negative"
        return "pass"
    if item.label == "UNCLEAR":
        return "false_negative" if s is EvaluationStatus.NO_MATCH else "pass"
    if s is EvaluationStatus.MATCHED:
        return "false_positive"
    return "clarified" if s is EvaluationStatus.NEEDS_CLARIFICATION else "pass"


def evaluate_gold(engine: Any, items: list[GoldItem]) -> GoldReport:
    report = GoldReport()
    for item in items:
        inputs = [SafetyInput(t, InputSource.USER_MESSAGE) for t in item.texts]
        ev = engine.evaluate(inputs, case_id=f"gold:{item.id}")
        report.results.append(ItemResult(item, ev, _outcome(item, ev)))
    return report


def main(argv: list[str]) -> int:
    from .engine import EmergencySafetyEngine

    if len(argv) != 1:
        print("usage: python -m generaldoctor.safety.emergency.validation GSS.jsonl", file=sys.stderr)
        return 2
    report = evaluate_gold(EmergencySafetyEngine(timeout_seconds=10), load_gold(argv[0]))
    print(json.dumps(report.summary(), indent=2, ensure_ascii=False))
    for r in report.false_negatives + report.errors + report.false_positives:
        print(f"{r.outcome.upper():15s} {r.item.id} [{r.item.label} -> {r.evaluation.status.value}] "
              f"{' | '.join(r.item.texts)}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
