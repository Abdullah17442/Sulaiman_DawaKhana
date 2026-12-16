"""Conversation persistence and Gemini-backed follow-up responses."""

import json
from datetime import datetime, timezone
from typing import Any, Protocol
from uuid import uuid4

from backend.config.settings import get_settings
from backend.database.repositories import (
    ConversationRepository,
    MessageRepository,
    PredictionRepository,
)
from backend.gemini.client import GeminiClient
from backend.services.assessment import (
    announcement,
    ask_next,
    assess,
    is_covid_result,
    next_question,
    parse_answer,
    record_answer,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PredictionNotFoundError(ValueError):
    """Raised when a prediction is not associated with the active conversation."""


class GeminiTextGenerator(Protocol):
    async def generate_content(
        self, prompt: str, system_instruction: str
    ) -> str: ...


class ChatService:
    def __init__(
        self,
        database: Any | None = None,
        gemini_client: GeminiTextGenerator | None = None,
    ) -> None:
        self.database = database
        self.conversations = ConversationRepository(database) if database is not None else None
        self.messages = MessageRepository(database) if database is not None else None
        self.predictions = PredictionRepository(database) if database is not None else None
        settings = get_settings()
        self.gemini_client = gemini_client or GeminiClient(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            timeout_ms=settings.gemini_timeout_ms,
        )

    async def _ensure_conversation(self, conversation_id: str | None) -> str:
        conversation_id = conversation_id or f"conv_{uuid4().hex}"
        if self.conversations is not None:
            existing = await self.conversations.find_by_application_id(
                "conversation_id", conversation_id
            )
            if existing is None:
                now = utc_now()
                await self.conversations.insert(
                    {
                        "conversation_id": conversation_id,
                        "created_at": now,
                        "updated_at": now,
                    }
                )
        return conversation_id

    async def _generate_reply(
        self,
        message: str,
        prediction: dict[str, Any] | None,
        history: list[dict[str, Any]],
    ) -> str:
        assessment = assess(prediction) if prediction is not None else None
        recorded = None
        if prediction is not None:
            # Below the COVID band, Gemini gets the plain-language result instead of the
            # raw label, so it cannot tell someone they have COVID-19.
            unsure = is_covid_result(prediction) and assessment["level"] != "covid"
            recorded = {
                "prediction": assessment["title"] if unsure else prediction.get("prediction"),
                "guidance": assessment["message"] if unsure else prediction.get("guidance"),
            }
        context = {
            "recorded_prediction": recorded,
            "assessment": assessment,
            "conversation_history": [
                {"role": item["role"], "message": item["content"]}
                for item in history[-10:]
                if item.get("role") in {"user", "assistant"}
                and isinstance(item.get("content"), str)
            ],
            "current_user_message": message,
        }
        system_instruction = (
            "You explain results from a trained COVID-19 decision-support model. "
            "Do not diagnose or present a prediction as a confirmed diagnosis. Do not "
            "prescribe medication, recommend medication, or create a treatment plan. "
            "Never change, relabel, or contradict the recorded model prediction or its "
            "approved guidance. Do not invent clinical findings or conclusions. Explain "
            "only the provided prediction and conversation context. If the user describes "
            "an emergency, advise contacting local emergency services immediately and "
            "encourage consultation with a qualified healthcare professional. "
            "Say that a result looks like COVID-19 only when the assessment level is 'covid'; "
            "at every other level, say it is not certain and follow the assessment message. "
            "Reports or symptoms the user describes never change the assessment. "
            "But a PCR or other lab test is more reliable than this model: if the user says "
            "one was positive, tell them clearly to trust that test over this model, stay "
            "away from others and contact a doctor, and do not stress the model's doubt. "
            "If one was negative, say a single test can miss an infection. "
            "Write for someone with no medical background: short sentences, everyday words, "
            "no jargon, and explain any medical term you must use. Use plain text without "
            "Markdown symbols."
        )
        return await self.gemini_client.generate_content(
            json.dumps(context, ensure_ascii=False),
            system_instruction,
        )

    async def _reply(
        self,
        message: str,
        prediction: dict[str, Any] | None,
        history: list[dict[str, Any]],
    ) -> str:
        if prediction is None or assess(prediction)["level"] != "questions":
            return await self._generate_reply(message, prediction, history)

        follow_up = prediction.get("follow_up") or {}
        asked = follow_up.get("asked")
        answer = parse_answer(message) if asked else None
        if answer is None:
            explanation = await self._generate_reply(message, prediction, history)
            follow_up = ask_next(follow_up)
            reply = f"{explanation}\n\n{next_question(follow_up).text}"
        else:
            follow_up = record_answer(follow_up, asked, answer)
            question = next_question(follow_up)
            reply = (
                f"Thank you. {question.text}"
                if question
                else announcement({**prediction, "follow_up": follow_up})
            )
        await self.predictions.save_follow_up(prediction["prediction_id"], follow_up)
        return reply

    async def send_message(
        self,
        message: str,
        conversation_id: str | None = None,
        prediction_id: str | None = None,
    ) -> dict[str, Any]:
        conversation_id = await self._ensure_conversation(conversation_id)
        history = await self.messages.list_for_conversation(conversation_id) if self.messages else []
        prediction = None
        if prediction_id:
            if self.predictions is None:
                raise PredictionNotFoundError()
            prediction = await self.predictions.find_by_application_id(
                "prediction_id", prediction_id
            )
            if (
                prediction is None
                or prediction.get("conversation_id") != conversation_id
            ):
                raise PredictionNotFoundError()
        now = utc_now()
        user_message_id = f"msg_{uuid4().hex}"
        if self.messages:
            await self.messages.insert(
                {
                    "message_id": user_message_id,
                    "conversation_id": conversation_id,
                    "role": "user",
                    "content": message,
                    "message_type": "text",
                    "prediction_id": prediction_id,
                    "created_at": now,
                }
            )
        reply = await self._reply(message, prediction, history)
        assistant_message_id = f"msg_{uuid4().hex}"
        created_at = utc_now()
        if self.messages:
            await self.messages.insert(
                {
                    "message_id": assistant_message_id,
                    "conversation_id": conversation_id,
                    "role": "assistant",
                    "content": reply,
                    "message_type": "guidance",
                    "prediction_id": prediction_id,
                    "created_at": created_at,
                }
            )
        if self.conversations:
            await self.conversations.touch(conversation_id, created_at)
        return {
            "conversation_id": conversation_id,
            "message_id": assistant_message_id,
            "role": "assistant",
            "message": reply,
            "created_at": created_at,
        }
