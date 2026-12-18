"""Chat with the real agent from the terminal: py -3.13 -m backend.try_agent"""

import asyncio

from pymongo import AsyncMongoClient

from backend.api.chat import _answering_follow_up
from backend.config import get_settings
from backend.database.setup import init_database
from backend.schemas.chat import ChatMessageRequest
from backend.services.agent_service import AgentService
from backend.services.chat_service import ChatService


async def main() -> None:
    settings = get_settings()
    if not settings.mongodb_uri or not settings.groq_api_key:
        print("Set MONGODB_URI and GROQ_API_KEY in backend/.env first.")
        return
    client = AsyncMongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    try:
        database = client[settings.mongodb_database]
        await init_database(database)
        agent = AgentService(database)
        chat = ChatService(database)
        conversation_id = None
        prediction_id = None
        print("Type a message, or 'exit' to quit.")
        while (message := input("\nYou: ").strip()) != "exit":
            if not message:
                continue
            try:
                req = ChatMessageRequest(
                    message=message,
                    conversation_id=conversation_id,
                    prediction_id=prediction_id,
                )
                service = (
                    chat if await _answering_follow_up(database, req) else agent
                )
                reply = await service.send_message(
                    message, conversation_id, prediction_id
                )
                conversation_id = reply["conversation_id"]
                prediction_id = reply.get("prediction_id") or prediction_id
                print("\nAgent:", reply["message"])
            except Exception as exc:
                print("ERROR:", repr(exc), "| cause:", repr(exc.__cause__))
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
