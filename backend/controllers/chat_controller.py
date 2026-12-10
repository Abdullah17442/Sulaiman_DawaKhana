"""Coordinates chat API requests with chat services."""

from backend.services.chat_service import ChatService


class ChatController:
    def __init__(self, service: ChatService | None = None) -> None:
        self.service = service or ChatService()
