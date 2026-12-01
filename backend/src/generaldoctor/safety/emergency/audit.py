"""Audit records for emergency evaluations.

Data minimisation: the raw text of an input is stored only when that input
supplied evidence for a matched or clarification rule. Other inputs are
recorded by SHA-256 and length only.

JsonlFileAuditSink writes append-only JSON lines chained by SHA-256 so that
editing or deleting a record is detectable with verify_chain().
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path
from typing import Protocol, Sequence

from .models import EmergencyEvaluation, SafetyInput

AUDIT_SCHEMA_VERSION = 1
GENESIS_HASH = "0" * 64


class AuditSink(Protocol):
    def record(self, record: dict) -> None: ...


def build_audit_record(evaluation: EmergencyEvaluation,
                       inputs: Sequence[SafetyInput] | None) -> dict:
    d = evaluation.to_dict()
    triggering = sorted({m.input_index for m in evaluation.triggering_evidence})
    inputs = list(inputs or [])
    return {
        "auditSchemaVersion": AUDIT_SCHEMA_VERSION,
        "event": "emergency_evaluation",
        "evaluationId": d["evaluationId"],
        "caseId": d["caseId"],
        "evaluatedAt": d["evaluatedAt"],
        "status": d["status"],
        "failureReason": evaluation.failure_reason,
        "failureDetail": evaluation.failure_detail,
        "engineVersion": d["engineVersion"],
        "ruleSetId": d["ruleSetId"],
        "ruleVersion": d["ruleVersion"],
        "ruleSetSha256": d["ruleSetSha256"],
        "clinicalApprovalStatus": d["clinicalApprovalStatus"],
        "matchedRules": d["matchedRules"],
        "clarificationRules": d["clarificationRules"],
        "mentions": [_mention(m) for m in evaluation.mentions],
        "messageIds": [m.message_id for m in evaluation.messages],
        "explanationsAllowed": d["explanationsAllowed"],
        "inputs": [
            {"inputIndex": i, "inputSource": item.source.value,
             "sha256": hashlib.sha256(item.text.encode("utf-8")).hexdigest(),
             "length": len(item.text)}
            for i, item in enumerate(inputs)
        ],
        "triggeringInputs": [
            {"inputIndex": i, "inputSource": inputs[i].source.value, "text": inputs[i].text}
            for i in triggering if i < len(inputs)
        ],
    }


def _mention(m) -> dict:
    return {
        "concept": m.concept_id,
        "matchedText": m.matched_text,
        "assertion": m.assertion.value,
        "severe": m.severe,
        "inputIndex": m.input_index,
        "modifiers": list(m.modifiers),
    }


class InMemoryAuditSink:
    def __init__(self) -> None:
        self.records: list[dict] = []

    def record(self, record: dict) -> None:
        self.records.append(record)


def _canonical(record: dict) -> bytes:
    return json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _record_hash(record_without_hash: dict) -> str:
    return hashlib.sha256(_canonical(record_without_hash)).hexdigest()


class JsonlFileAuditSink:
    """Append-only, hash-chained JSON Lines audit file."""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self._lock = threading.Lock()

    def _last_hash(self) -> str:
        if not self.path.exists():
            return GENESIS_HASH
        last = None
        with self.path.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    last = line
        return GENESIS_HASH if last is None else json.loads(last)["recordHash"]

    def record(self, record: dict) -> None:
        with self._lock:
            entry = dict(record)
            entry["prevHash"] = self._last_hash()
            entry["recordHash"] = _record_hash(entry)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(_canonical(entry).decode("utf-8") + "\n")
                f.flush()
                os.fsync(f.fileno())


def verify_chain(path: Path | str) -> bool:
    prev = GENESIS_HASH
    try:
        with Path(path).open("r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                entry = json.loads(line)
                claimed = entry.pop("recordHash")
                if entry.get("prevHash") != prev or _record_hash(entry) != claimed:
                    return False
                prev = claimed
    except (OSError, ValueError, KeyError):
        return False
    return True
