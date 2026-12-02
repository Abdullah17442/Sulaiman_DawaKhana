"""Gemini second opinion on whether a case is an emergency (ER-15).

The safety gate calls `assess` only after the phrase rules have run, and the
answer can only make the result more urgent.
"""

from __future__ import annotations

import json
from typing import Any, Sequence

from generaldoctor.safety.emergency.models import ModelAssessment, ModelVerdict, SafetyInput


class GeminiSecondOpinion:
    def __init__(self, client: Any, *, model: str):
        self._client = client
        self._model = model

    def assess(self, inputs: Sequence[SafetyInput]) -> ModelAssessment:
        response = self._client.models.generate_content(model=self._model, contents="", config={})
        data = json.loads(response.text)
        return ModelAssessment(
            verdict=ModelVerdict(data["verdict"]),
            warning_sign=data.get("warning_sign"),
            evidence=tuple(data.get("evidence", ())),
            model_id=self._model,
        )
