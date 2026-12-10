"""Skeleton for conversation and Gemini-backed chat workflows."""

from typing import Any


class ChatService:
    async def send_message(
        self,
        message: str,
        conversation_id: str | None = None,
        prediction_id: str | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError("Chat and Gemini service is not initialized")
