"""Audit logging of every emergency evaluation (GDM-S14 record keeping)."""

import hashlib
import json

from generaldoctor.safety.emergency.audit import (
    InMemoryAuditSink,
    JsonlFileAuditSink,
    verify_chain,
)
from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.models import EvaluationStatus as S, InputSource, SafetyInput


def test_match_records_rule_evidence_text_result_time_source_and_approval():
    sink = InMemoryAuditSink()
    text = "Since lunch I have severe chest pain"
    result = EmergencySafetyEngine(audit_sink=sink).evaluate(
        [SafetyInput(text, InputSource.USER_ANSWER)], case_id="case-1")
    assert result.audit_recorded is True
    [rec] = sink.records
    assert rec["evaluationId"] == result.evaluation_id
    assert rec["caseId"] == "case-1"
    assert rec["status"] == "matched"
    assert rec["evaluatedAt"] == result.evaluated_at
    rule = next(r for r in rec["matchedRules"] if r["ruleId"] == "EMR-001")
    assert rule["ruleVersion"] == "0.1.0"
    assert rule["clinicalApprovalStatus"] == "draft"
    assert rule["evidence"][0]["matchedText"] == "chest pain"
    assert rec["triggeringInputs"] == [{"inputIndex": 0, "inputSource": "user_answer", "text": text}]
    assert rec["ruleVersion"] == "0.1.0-draft"
    assert rec["messageIds"] == [m.message_id for m in result.messages]


def test_negated_mentions_are_recorded_for_review():
    sink = InMemoryAuditSink()
    EmergencySafetyEngine(audit_sink=sink).evaluate("I never coughed blood")
    [rec] = sink.records
    assert rec["status"] == "no_match"
    assert rec["mentions"][0]["assertion"] == "negated"


def test_no_match_does_not_store_raw_text_only_a_hash():
    sink = InMemoryAuditSink()
    text = "My name is Ali and I want my report explained"
    EmergencySafetyEngine(audit_sink=sink).evaluate(text)
    [rec] = sink.records
    assert rec["triggeringInputs"] == []
    assert text not in json.dumps(rec)
    assert rec["inputs"] == [{"inputIndex": 0, "inputSource": "user_message",
                              "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                              "length": len(text)}]


def test_engine_failure_is_recorded_as_unavailable_with_reason(tmp_path):
    sink = InMemoryAuditSink()
    EmergencySafetyEngine(tmp_path / "missing.json", audit_sink=sink).evaluate("I fainted")
    [rec] = sink.records
    assert rec["status"] == "engine_unavailable"
    assert rec["failureReason"] == "config_missing"
    assert rec["messageIds"] == ["MSG-GENERIC-URGENT-FALLBACK"]


class _BrokenSink:
    def record(self, record):
        raise OSError("disk full")


def test_audit_failure_never_suppresses_urgent_guidance():
    result = EmergencySafetyEngine(audit_sink=_BrokenSink()).evaluate("I am coughing blood")
    assert result.status is S.MATCHED
    assert result.message.message_id == "MSG-URGENT-EMR-005"
    assert result.audit_recorded is False


def test_jsonl_sink_appends_hash_chained_records(tmp_path):
    path = tmp_path / "emergency.audit.jsonl"
    engine = EmergencySafetyEngine(audit_sink=JsonlFileAuditSink(path))
    engine.evaluate("I fainted")
    engine.evaluate("hello")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[1])["prevHash"] == json.loads(lines[0])["recordHash"]
    assert verify_chain(path) is True


def test_jsonl_chain_continues_after_reopening(tmp_path):
    path = tmp_path / "emergency.audit.jsonl"
    EmergencySafetyEngine(audit_sink=JsonlFileAuditSink(path)).evaluate("I fainted")
    EmergencySafetyEngine(audit_sink=JsonlFileAuditSink(path)).evaluate("hello")
    assert verify_chain(path) is True


def test_tampering_with_an_audit_record_is_detected(tmp_path):
    path = tmp_path / "emergency.audit.jsonl"
    EmergencySafetyEngine(audit_sink=JsonlFileAuditSink(path)).evaluate("I fainted")
    path.write_text(path.read_text(encoding="utf-8").replace('"matched"', '"no_match"'), encoding="utf-8")
    assert verify_chain(path) is False
