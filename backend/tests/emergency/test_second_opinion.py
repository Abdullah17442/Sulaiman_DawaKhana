"""ER-15: a model second opinion can escalate the rule result, never lower it.

The model is a fake: the gate must never need a real client.
"""

import threading
import time

import pytest

from generaldoctor.safety.emergency.audit import InMemoryAuditSink
from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.messages import GENERIC_URGENT_MESSAGE, MODEL_CLARIFICATION_MESSAGE
from generaldoctor.safety.emergency.models import (
    EvaluationStatus as S,
    InputSource,
    ModelAssessment,
    ModelVerdict,
)
from generaldoctor.safety.gate import CaseSafetyContext, Checkpoint, SafetyGate


class FakeModel:
    def __init__(self, verdict=ModelVerdict.NOT_EMERGENCY, warning_sign=None, evidence=()):
        self.calls = 0
        self.assessment = ModelAssessment(verdict=verdict, warning_sign=warning_sign,
                                          evidence=tuple(evidence), model_id="fake-model")

    def assess(self, inputs):
        self.calls += 1
        return self.assessment


class Downstream:
    def __init__(self):
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return "explanation"


@pytest.fixture(scope="module")
def engine():
    return EmergencySafetyEngine()


def case_with(*texts):
    case = CaseSafetyContext("case-1")
    for t in texts:
        case.add(t, InputSource.USER_MESSAGE)
    return case


UNKNOWN_EMERGENCY = "my lips have turned blue and my throat is closing up"


def test_model_emergency_turns_rule_no_match_into_urgent_guidance(engine):
    model = FakeModel(ModelVerdict.EMERGENCY, "anaphylaxis", ["throat is closing up"])
    step = Downstream()
    outcome = SafetyGate(engine, second_opinion=model).run_guarded(
        case_with(UNKNOWN_EMERGENCY), Checkpoint.BEFORE_LLM, step)
    assert outcome.decision.status is S.MATCHED
    assert outcome.decision.proceed is False
    assert outcome.decision.user_message == GENERIC_URGENT_MESSAGE
    assert step.calls == 0


def test_model_emergency_turns_rule_clarification_into_urgent_guidance(engine):
    model = FakeModel(ModelVerdict.EMERGENCY, "severe_chest_pain", ["crushing chest pain"])
    decision = SafetyGate(engine, second_opinion=model).check(
        case_with("I have chest pain"), Checkpoint.FIRST_MESSAGE)
    assert decision.status is S.MATCHED
    assert decision.user_message == GENERIC_URGENT_MESSAGE


def test_model_possible_turns_rule_no_match_into_a_safe_clarification(engine):
    model = FakeModel(ModelVerdict.POSSIBLE, None, ["my lips look a bit blue"])
    step = Downstream()
    outcome = SafetyGate(engine, second_opinion=model).run_guarded(
        case_with("my lips look a bit blue"), Checkpoint.BEFORE_LLM, step)
    assert outcome.decision.status is S.NEEDS_CLARIFICATION
    assert outcome.decision.proceed is False
    message = outcome.decision.user_message
    assert message == MODEL_CLARIFICATION_MESSAGE
    assert message.kind == "clarification"
    assert "seek urgent medical care" in message.text
    assert step.calls == 0


def test_model_possible_keeps_the_rules_more_specific_clarification(engine):
    model = FakeModel(ModelVerdict.POSSIBLE)
    gate_without = SafetyGate(engine)
    gate_with = SafetyGate(engine, second_opinion=model)
    rule_only = gate_without.check(case_with("I have chest pain"), Checkpoint.FIRST_MESSAGE)
    combined = gate_with.check(case_with("I have chest pain"), Checkpoint.FIRST_MESSAGE)
    assert combined.status is S.NEEDS_CLARIFICATION
    assert combined.user_message.message_id == rule_only.user_message.message_id


# --- the model can never lower a rule result --------------------------------------

def test_rule_match_is_shown_without_asking_the_model(engine):
    model = FakeModel(ModelVerdict.NOT_EMERGENCY)
    decision = SafetyGate(engine, second_opinion=model).check(
        case_with("I am coughing blood"), Checkpoint.FIRST_MESSAGE)
    assert decision.status is S.MATCHED
    assert decision.user_message.message_id == "MSG-URGENT-EMR-005"
    assert model.calls == 0


def test_engine_failure_is_not_overridden_by_the_model(tmp_path):
    model = FakeModel(ModelVerdict.NOT_EMERGENCY)
    gate = SafetyGate(EmergencySafetyEngine(tmp_path / "missing.json"), second_opinion=model)
    decision = gate.check(case_with("hello"), Checkpoint.FIRST_MESSAGE)
    assert decision.status is S.ENGINE_UNAVAILABLE
    assert model.calls == 0


@pytest.mark.parametrize("text, rule_status", [
    ("Please explain my report", S.NO_MATCH),
    ("I have chest pain", S.NEEDS_CLARIFICATION),
])
def test_model_not_emergency_leaves_rule_result_unchanged(engine, text, rule_status):
    model = FakeModel(ModelVerdict.NOT_EMERGENCY)
    decision = SafetyGate(engine, second_opinion=model).check(case_with(text), Checkpoint.FIRST_MESSAGE)
    assert decision.status is rule_status
    assert model.calls == 1


# --- model failure: the rule result stands (product decision 2026-12-02) ----------------

class FailingModel:
    def assess(self, inputs):
        raise ConnectionError("Gemini API unreachable")


def test_model_error_leaves_rule_result_and_lets_guidance_proceed(engine):
    step = Downstream()
    outcome = SafetyGate(engine, second_opinion=FailingModel()).run_guarded(
        case_with("Please explain my report"), Checkpoint.BEFORE_LLM, step)
    assert outcome.decision.status is S.NO_MATCH
    assert outcome.decision.proceed is True
    assert step.calls == 1


class HangingModel:
    def __init__(self):
        self.release = threading.Event()

    def assess(self, inputs):
        self.release.wait(10)
        return ModelAssessment(ModelVerdict.EMERGENCY, None, (), "slow-model")


def test_model_timeout_returns_rule_result_without_waiting_for_the_model(engine):
    model = HangingModel()
    gate = SafetyGate(engine, second_opinion=model, second_opinion_timeout=0.2)
    started = time.monotonic()
    decision = gate.check(case_with("Please explain my report"), Checkpoint.FIRST_MESSAGE)
    elapsed = time.monotonic() - started
    model.release.set()
    assert decision.status is S.NO_MATCH
    assert elapsed < 2.0


class MalformedModel:
    def __init__(self, value):
        self.value = value

    def assess(self, inputs):
        return self.value


@pytest.mark.parametrize("text, model, expected_status", [
    ("Please explain my report", FakeModel(ModelVerdict.EMERGENCY, "anaphylaxis", ["throat"]), "escalated"),
    ("Please explain my report", FakeModel(ModelVerdict.NOT_EMERGENCY), "unchanged"),
    ("Please explain my report", FailingModel(), "unavailable"),
    ("I am coughing blood", FakeModel(ModelVerdict.NOT_EMERGENCY), "not_asked"),
])
def test_result_records_whether_the_model_changed_it(engine, text, model, expected_status):
    decision = SafetyGate(engine, second_opinion=model).check(case_with(text), Checkpoint.FIRST_MESSAGE)
    record = decision.evaluation.to_dict()["secondOpinion"]
    assert record["status"] == expected_status
    if expected_status == "escalated":
        assert record["verdict"] == "emergency"
        assert record["warningSign"] == "anaphylaxis"
        assert record["evidence"] == ["throat"]
        assert record["modelId"] == "fake-model"


@pytest.mark.parametrize("model, status, evidence", [
    (FakeModel(ModelVerdict.EMERGENCY, "anaphylaxis", ["throat is closing"]), "escalated",
     ["throat is closing"]),
    (FakeModel(ModelVerdict.NOT_EMERGENCY, None, ["my report"]), "unchanged", []),   # no quotes kept
    (FailingModel(), "unavailable", []),
])
def test_each_model_consultation_is_audited(engine, model, status, evidence):
    sink = InMemoryAuditSink()
    decision = SafetyGate(engine, second_opinion=model, audit_sink=sink).check(
        case_with("Please explain my report"), Checkpoint.FIRST_MESSAGE)
    [record] = sink.records
    assert record["event"] == "model_second_opinion"
    assert record["evaluationId"] == decision.evaluation.evaluation_id
    assert record["caseId"] == "case-1"
    assert record["secondOpinionStatus"] == status
    assert record["evidence"] == evidence
    assert record["resultStatus"] == decision.status.value
    assert isinstance(record["latencyMs"], int)


class BrokenSink:
    def record(self, record):
        raise OSError("audit store down")


def test_audit_failure_never_hides_a_model_escalation(engine):
    model = FakeModel(ModelVerdict.EMERGENCY, "anaphylaxis", ["throat"])
    decision = SafetyGate(engine, second_opinion=model, audit_sink=BrokenSink()).check(
        case_with(UNKNOWN_EMERGENCY), Checkpoint.FIRST_MESSAGE)
    assert decision.status is S.MATCHED
    assert decision.user_message == GENERIC_URGENT_MESSAGE


def test_result_has_no_second_opinion_when_no_model_is_configured(engine):
    decision = SafetyGate(engine).check(case_with("Please explain my report"), Checkpoint.FIRST_MESSAGE)
    assert decision.evaluation.to_dict()["secondOpinion"] is None


@pytest.mark.parametrize("value", [
    None,
    {"verdict": "emergency"},
    ModelAssessment("emergency", None, (), "m"),      # a plain string, not a ModelVerdict
])
def test_malformed_model_output_leaves_rule_result(engine, value):
    decision = SafetyGate(engine, second_opinion=MalformedModel(value)).check(
        case_with("Please explain my report"), Checkpoint.FIRST_MESSAGE)
    assert decision.status is S.NO_MATCH
