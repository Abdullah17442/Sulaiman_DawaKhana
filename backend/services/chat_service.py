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
        context = {
            "recorded_prediction": (
                {
                    "prediction": prediction.get("prediction"),
                    "guidance": prediction.get("guidance"),
                }
                if prediction is not None
                else None
            ),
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
            "encourage consultation with a qualified healthcare professional."
        )
        return await self.gemini_client.generate_content(
            json.dumps(context, ensure_ascii=False),
            system_instruction,
        )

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
        reply = await self._generate_reply(message, prediction, history)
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
