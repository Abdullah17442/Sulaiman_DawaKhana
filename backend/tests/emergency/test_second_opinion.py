"""ER-15: a model second opinion can escalate the rule result, never lower it.

The model is a fake: the gate must never need a real client.
"""

import pytest

from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.messages import GENERIC_URGENT_MESSAGE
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
