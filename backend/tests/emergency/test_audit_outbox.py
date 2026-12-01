"""ER-09: audit failures never delay or block urgent guidance; records are
buffered durably and delivered in order once the primary store recovers."""

import json
import time

from generaldoctor.safety.emergency.audit import JsonlFileAuditSink, OutboxAuditSink, verify_chain
from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.models import EvaluationStatus as S


class FlakyPrimary:
    def __init__(self, inner):
        self.inner = inner
        self.down = True

    def record(self, record):
        if self.down:
            raise OSError("audit store unavailable")
        self.inner.record(record)


class SlowPrimary:
    def __init__(self, inner, delay):
        self.inner, self.delay = inner, delay

    def record(self, record):
        time.sleep(self.delay)
        self.inner.record(record)


def test_failing_primary_buffers_record_and_reports_degraded(tmp_path):
    primary = FlakyPrimary(JsonlFileAuditSink(tmp_path / "audit.jsonl"))
    sink = OutboxAuditSink(primary, tmp_path / "outbox.jsonl", background=False)
    result = EmergencySafetyEngine(audit_sink=sink).evaluate("I am coughing blood")
    sink.flush()
    assert result.status is S.MATCHED and result.audit_recorded is True
    health = sink.health()
    assert health["status"] == "degraded" and health["pending"] == 1 and health["failures"] >= 1


def test_buffered_records_are_delivered_in_order_after_recovery(tmp_path):
    primary = FlakyPrimary(JsonlFileAuditSink(tmp_path / "audit.jsonl"))
    sink = OutboxAuditSink(primary, tmp_path / "outbox.jsonl", background=False)
    engine = EmergencySafetyEngine(audit_sink=sink)
    ids = [engine.evaluate(t).evaluation_id for t in ("I fainted", "hello", "I am coughing blood")]
    sink.flush()
    primary.down = False
    sink.flush()
    written = [json.loads(l)["evaluationId"] for l in (tmp_path / "audit.jsonl").read_text("utf-8").splitlines()]
    assert written == ids
    assert verify_chain(tmp_path / "audit.jsonl") is True
    assert sink.health() == {"status": "ok", "pending": 0, "failures": sink.health()["failures"],
                             "lastError": None}


def test_outbox_survives_restart(tmp_path):
    primary = FlakyPrimary(JsonlFileAuditSink(tmp_path / "audit.jsonl"))
    first = OutboxAuditSink(primary, tmp_path / "outbox.jsonl", background=False)
    EmergencySafetyEngine(audit_sink=first).evaluate("I fainted")
    first.flush()
    primary.down = False
    second = OutboxAuditSink(primary, tmp_path / "outbox.jsonl", background=False)
    assert second.health()["pending"] == 1
    second.flush()
    assert len((tmp_path / "audit.jsonl").read_text("utf-8").splitlines()) == 1


def test_slow_audit_store_does_not_delay_urgent_guidance(tmp_path):
    slow = SlowPrimary(JsonlFileAuditSink(tmp_path / "audit.jsonl"), delay=0.5)
    sink = OutboxAuditSink(slow, tmp_path / "outbox.jsonl", background=True)
    engine = EmergencySafetyEngine(audit_sink=sink)
    engine.evaluate("warm up")
    t0 = time.monotonic()
    result = engine.evaluate("I am coughing blood")
    elapsed = time.monotonic() - t0
    sink.close(timeout=5)
    assert result.status is S.MATCHED
    assert elapsed < 0.25
    assert len((tmp_path / "audit.jsonl").read_text("utf-8").splitlines()) == 2
