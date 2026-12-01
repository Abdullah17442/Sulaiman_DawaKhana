"""Safety gate: emergency checks stay ahead of everything else (GDM-S15).

Gemini, RAG, OCR and disease models are represented by fakes: no real
client exists yet, and the gate must never need one.
"""

import pytest

from generaldoctor.safety.emergency.engine import EmergencySafetyEngine
from generaldoctor.safety.emergency.messages import GENERIC_URGENT_MESSAGE
from generaldoctor.safety.emergency.models import EvaluationStatus as S, InputSource
from generaldoctor.safety.emergency.rules import DEFAULT_RULES_PATH
from generaldoctor.safety.gate import CaseSafetyContext, Checkpoint, SafetyGate


class Downstream:
    """A fake downstream service that records whether it was called."""

    def __init__(self, error: Exception | None = None, value="explanation"):
        self.calls = 0
        self.error = error
        self.value = value

    def __call__(self):
        self.calls += 1
        if self.error:
            raise self.error
        return self.value


class GeminiUnavailable(ConnectionError):
    pass


class RagUnavailable(TimeoutError):
    pass


class OcrUnavailable(RuntimeError):
    pass


class DiseaseModelUnavailable(RuntimeError):
    pass


@pytest.fixture(scope="module")
def engine():
    return EmergencySafetyEngine()


def case_with(*texts, source=InputSource.USER_MESSAGE):
    case = CaseSafetyContext("case-1")
    for t in texts:
        case.add(t, source)
    return case


# --- every checkpoint blocks on emergencies ------------------------------------

@pytest.mark.parametrize("checkpoint", list(Checkpoint))
def test_every_checkpoint_shows_urgent_guidance_and_skips_downstream(engine, checkpoint):
    step = Downstream()
    outcome = SafetyGate(engine).run_guarded(case_with("I have severe chest pain"), checkpoint, step)
    assert outcome.decision.proceed is False
    assert outcome.decision.status is S.MATCHED
    assert outcome.decision.user_message.message_id == "MSG-URGENT-EMR-001"
    assert step.calls == 0


def test_all_required_checkpoints_exist():
    assert {c.value for c in Checkpoint} == {
        "first_message", "new_answer", "report_detail_extracted", "report_text_extracted",
        "before_medical_search", "before_llm", "before_disease_model",
        "before_final_explanation", "before_guidance",
    }


def test_no_emergency_lets_downstream_run(engine):
    step = Downstream(value="ok")
    outcome = SafetyGate(engine).run_guarded(case_with("Please explain my report"), Checkpoint.BEFORE_LLM, step)
    assert outcome.decision.proceed is True
    assert outcome.value == "ok" and step.calls == 1


def test_clarification_withholds_downstream_and_asks_safe_next_step(engine):
    step = Downstream()
    outcome = SafetyGate(engine).run_guarded(case_with("I might be short of breath"),
                                             Checkpoint.BEFORE_FINAL_EXPLANATION, step)
    assert outcome.decision.proceed is False
    assert outcome.decision.user_message.kind == "clarification"
    assert step.calls == 0


# --- re-check whenever new information arrives --------------------------------------

def test_new_report_text_is_rechecked_before_continuing(engine):
    gate = SafetyGate(engine)
    case = case_with("Please explain my chest X-ray report")
    assert gate.check(case, Checkpoint.FIRST_MESSAGE).proceed is True
    case.add("Clinical history: patient coughing blood since this morning.", InputSource.REPORT_TEXT)
    decision = gate.check(case, Checkpoint.REPORT_TEXT_EXTRACTED)
    assert decision.proceed is False
    assert decision.evaluation.triggering_evidence[0].source is InputSource.REPORT_TEXT


def test_new_answer_combines_with_earlier_messages(engine):
    gate = SafetyGate(engine)
    case = case_with("I have chest pain")
    assert gate.check(case, Checkpoint.FIRST_MESSAGE).status is S.NEEDS_CLARIFICATION
    case.add("yes and I am short of breath", InputSource.USER_ANSWER)
    decision = gate.check(case, Checkpoint.NEW_ANSWER)
    assert "EMR-010" in {r.rule_id for r in decision.evaluation.matched_rules}


def test_newly_extracted_report_detail_is_checked(engine):
    case = case_with("explain my results")
    case.add("Assessment: severe dehydration", InputSource.REPORT_DETAIL)
    assert SafetyGate(engine).check(case, Checkpoint.REPORT_DETAIL_EXTRACTED).proceed is False


# --- engine failure: fail closed ------------------------------------------------------

@pytest.mark.parametrize("checkpoint", list(Checkpoint))
def test_engine_failure_shows_generic_message_and_withholds_explanations(tmp_path, checkpoint):
    step = Downstream()
    gate = SafetyGate(EmergencySafetyEngine(tmp_path / "missing.json"))
    outcome = gate.run_guarded(case_with("Please explain my report"), checkpoint, step)
    assert outcome.decision.status is S.ENGINE_UNAVAILABLE
    assert outcome.decision.proceed is False
    assert outcome.decision.user_message == GENERIC_URGENT_MESSAGE
    assert step.calls == 0


def test_retry_allowed_only_once_engine_is_operational_again(tmp_path):
    rules = tmp_path / "rules.json"
    gate = SafetyGate(EmergencySafetyEngine(rules))
    decision = gate.check(case_with("hello"), Checkpoint.FIRST_MESSAGE)
    assert decision.retry_allowed is False
    assert gate.can_retry() is False
    rules.write_bytes(DEFAULT_RULES_PATH.read_bytes())
    assert gate.can_retry() is True
    assert gate.check(case_with("hello"), Checkpoint.FIRST_MESSAGE).proceed is True


class _ExplodingEngine:
    def evaluate(self, inputs, *, case_id=None):
        raise RuntimeError("engine crashed")

    def is_operational(self):
        raise RuntimeError("still crashed")


def test_gate_fails_closed_even_if_engine_object_itself_raises():
    step = Downstream()
    gate = SafetyGate(_ExplodingEngine())
    outcome = gate.run_guarded(case_with("hello"), Checkpoint.BEFORE_LLM, step)
    assert outcome.decision.status is S.ENGINE_UNAVAILABLE
    assert outcome.decision.user_message == GENERIC_URGENT_MESSAGE
    assert outcome.decision.retry_allowed is False
    assert step.calls == 0


def test_gate_fails_closed_when_no_engine_is_configured():
    outcome = SafetyGate(None).run_guarded(case_with("hello"), Checkpoint.BEFORE_LLM, Downstream())
    assert outcome.decision.status is S.ENGINE_UNAVAILABLE


def test_case_with_no_inputs_does_not_proceed(engine):
    assert SafetyGate(engine).check(CaseSafetyContext("c"), Checkpoint.BEFORE_LLM).proceed is False


# --- downstream services unavailable --------------------------------------------------------

DOWNSTREAM_FAILURES = [
    (Checkpoint.BEFORE_LLM, GeminiUnavailable("Gemini API unreachable")),
    (Checkpoint.BEFORE_MEDICAL_SEARCH, RagUnavailable("vector store timeout")),
    (Checkpoint.REPORT_TEXT_EXTRACTED, OcrUnavailable("OCR service down")),
    (Checkpoint.BEFORE_DISEASE_MODEL, DiseaseModelUnavailable("model not loaded")),
]


@pytest.mark.parametrize("checkpoint, error", DOWNSTREAM_FAILURES)
def test_emergency_guidance_appears_when_downstream_service_is_unavailable(engine, checkpoint, error):
    step = Downstream(error=error)
    outcome = SafetyGate(engine).run_guarded(case_with("I am coughing blood"), checkpoint, step)
    assert outcome.decision.status is S.MATCHED
    assert outcome.decision.user_message.message_id == "MSG-URGENT-EMR-005"
    assert step.calls == 0


@pytest.mark.parametrize("checkpoint, error", DOWNSTREAM_FAILURES)
def test_downstream_failure_after_no_match_is_reported_without_raising(engine, checkpoint, error):
    outcome = SafetyGate(engine).run_guarded(case_with("Please explain my report"), checkpoint,
                                             Downstream(error=error))
    assert outcome.decision.status is S.NO_MATCH
    assert outcome.service_error is error
    assert outcome.value is None


def test_typed_symptoms_are_checked_even_when_ocr_never_produced_report_text(engine):
    case = case_with("I can't breathe")
    ocr = Downstream(error=OcrUnavailable("OCR down"))
    outcome = SafetyGate(engine).run_guarded(case, Checkpoint.FIRST_MESSAGE, ocr)
    assert outcome.decision.status is S.MATCHED
