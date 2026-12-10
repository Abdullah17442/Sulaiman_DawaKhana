from fastapi import APIRouter

from backend.api.errors import api_error
from backend.schemas.chat import ChatMessageRequest

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/message")
async def send_message(request: ChatMessageRequest):
    return api_error(
        503,
        "AI_SERVICE_UNAVAILABLE",
        "The chat service is not initialized.",
    )


@router.get("/history")
async def chat_history(conversation_id: str):
    return api_error(404, "NOT_FOUND", "Conversation not found.")


@router.get("/{conversation_id}")
async def get_conversation(conversation_id: str):
    return api_error(404, "NOT_FOUND", "Conversation not found.")


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str):
    return api_error(404, "NOT_FOUND", "Conversation not found.")
