"""Conversation persistence and Gemini-backed follow-up responses."""

from datetime import datetime, timezone
import os
from typing import Any
from uuid import uuid4

from backend.database.repositories import (
    ConversationRepository,
    MessageRepository,
    PredictionRepository,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ChatService:
    def __init__(self, database: Any | None = None) -> None:
        self.database = database
        self.conversations = ConversationRepository(database) if database is not None else None
        self.messages = MessageRepository(database) if database is not None else None
        self.predictions = PredictionRepository(database) if database is not None else None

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

    def _fallback_reply(
        self,
        message: str,
        prediction: dict[str, Any] | None,
    ) -> str:
        if prediction is not None:
            label = prediction.get("prediction", "an unspecified result")
            return (
                f"The recorded model result is {label}. This is decision support, "
                "not a confirmed diagnosis. I can discuss the result and its limitations, "
                "but you should consult a qualified healthcare professional."
            )
        return (
            "I can help explain the model result and its limitations. "
            "For medical symptoms or concerns, consult a qualified healthcare professional."
        )

    async def _generate_reply(
        self,
        message: str,
        prediction: dict[str, Any] | None,
        history: list[dict[str, Any]],
    ) -> str:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return self._fallback_reply(message, prediction)

        context = []
        if prediction:
            context.append(
                "Recorded trained-model prediction "
                f"(must not be changed): {prediction.get('prediction')}. "
                f"Guidance: {prediction.get('guidance')}"
            )
        for item in history[-10:]:
            context.append(f"{item.get('role')}: {item.get('content')}")
        prompt = (
            "You are a medical decision-support assistant. Explain the available "
            "model result only; never confirm a diagnosis or invent clinical findings. "
            "Direct the user to qualified care. "
            f"Context:\n{' '.join(context)}\nUser: {message}"
        )
        try:
            from google import genai

            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
                contents=prompt,
            )
            return getattr(response, "text", None) or self._fallback_reply(message, prediction)
        except Exception:
            return self._fallback_reply(message, prediction)

    async def send_message(
        self,
        message: str,
        conversation_id: str | None = None,
        prediction_id: str | None = None,
    ) -> dict[str, Any]:
        conversation_id = await self._ensure_conversation(conversation_id)
        history = await self.messages.list_for_conversation(conversation_id) if self.messages else []
        prediction = None
        if prediction_id and self.predictions:
            prediction = await self.predictions.find_by_application_id(
                "prediction_id", prediction_id
            )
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
