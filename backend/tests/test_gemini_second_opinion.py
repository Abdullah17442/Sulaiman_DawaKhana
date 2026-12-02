"""ER-15: the Gemini adapter that gives the safety gate a second opinion.

A fake client stands in for google-genai: tests never call the real API.
"""

import json
from types import SimpleNamespace

from generaldoctor.model_check.gemini import GeminiSecondOpinion
from generaldoctor.safety.emergency.models import InputSource, ModelAssessment, ModelVerdict, SafetyInput


class FakeClient:
    def __init__(self, reply_text):
        self.reply_text = reply_text
        self.calls = []
        self.models = self

    def generate_content(self, *, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        return SimpleNamespace(text=self.reply_text)


def reply(**fields):
    return json.dumps(fields)


INPUTS = [SafetyInput("my throat is closing up", InputSource.USER_MESSAGE)]


def test_valid_reply_becomes_a_model_assessment():
    client = FakeClient(reply(verdict="emergency", warning_sign="anaphylaxis",
                              evidence=["my throat is closing up"]))
    result = GeminiSecondOpinion(client, model="gemini-test").assess(INPUTS)
    assert result == ModelAssessment(verdict=ModelVerdict.EMERGENCY, warning_sign="anaphylaxis",
                                     evidence=("my throat is closing up",), model_id="gemini-test")
