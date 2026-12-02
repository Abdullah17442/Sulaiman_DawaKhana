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


def build_second_opinion_record(evaluation: EmergencyEvaluation, latency_ms: int) -> dict:
    """ER-15: one record per model consultation. Quotes are kept only on escalation."""
    a = evaluation.second_opinion
    escalated = evaluation.second_opinion_status == "escalated"
    return {
        "auditSchemaVersion": AUDIT_SCHEMA_VERSION,
        "event": "model_second_opinion",
        "evaluationId": evaluation.evaluation_id,
        "caseId": evaluation.case_id,
        "secondOpinionStatus": evaluation.second_opinion_status,
        "verdict": None if a is None else a.verdict.value,
        "warningSign": None if a is None else a.warning_sign,
        "modelId": None if a is None else a.model_id,
        "evidence": list(a.evidence) if escalated and a is not None else [],
        "resultStatus": evaluation.status.value,
        "latencyMs": latency_ms,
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


class OutboxAuditSink:
    """Durable local outbox in front of a primary audit sink (ER-09).

    record() only appends to a local JSONL outbox (fast, fsync'd), so a slow
    or failing primary store never delays urgent guidance. A drainer
    forwards records to the primary in order and removes them once written;
    the primary computes its hash chain at that point, so the chain stays
    intact. health() reports "degraded" while records are pending or the
    last delivery failed.
    """

    def __init__(self, primary: AuditSink, outbox_path: Path | str, *,
                 background: bool = True, retry_seconds: float = 5.0):
        self.primary = primary
        self.path = Path(outbox_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._append_lock = threading.Lock()
        self._drain_lock = threading.Lock()
        self._failures = 0
        self._last_error: str | None = None
        self._retry = retry_seconds
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._worker = None
        if background:
            self._worker = threading.Thread(target=self._run, name="audit-outbox", daemon=True)
            self._worker.start()

    def record(self, record: dict) -> None:
        line = _canonical(record).decode("utf-8") + "\n"
        with self._append_lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
                os.fsync(f.fileno())
        self._wake.set()

    def _pending_lines(self) -> list[str]:
        if not self.path.exists():
            return []
        with self.path.open("r", encoding="utf-8") as f:
            return [line for line in f if line.strip()]

    def flush(self) -> int:
        """Deliver pending records in order; returns how many were delivered."""
        with self._drain_lock:
            with self._append_lock:
                pending = self._pending_lines()
            delivered = 0
            for line in pending:
                try:
                    self.primary.record(json.loads(line))
                except Exception as e:
                    self._failures += 1
                    self._last_error = f"{type(e).__name__}: {e}"
                    break
                delivered += 1
            if delivered:
                with self._append_lock:
                    remaining = self._pending_lines()[delivered:]
                    tmp = self.path.with_name(self.path.name + ".tmp")
                    tmp.write_text("".join(remaining), encoding="utf-8")
                    os.replace(tmp, self.path)
            if delivered == len(pending):
                self._last_error = None
            return delivered

    def health(self) -> dict:
        with self._append_lock:
            pending = len(self._pending_lines())
        degraded = pending > 0 or self._last_error is not None
        return {"status": "degraded" if degraded else "ok", "pending": pending,
                "failures": self._failures, "lastError": self._last_error}

    def _run(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(self._retry)
            self._wake.clear()
            try:
                self.flush()
            except Exception:       # never let the drainer die
                self._failures += 1

    def close(self, timeout: float | None = None) -> None:
        self._stop.set()
        self._wake.set()
        if self._worker is not None:
            self._worker.join(timeout)
        self.flush()
