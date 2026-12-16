"""Chat with the real agent from the terminal: py -3.13 -m backend.try_agent"""

import asyncio

from pymongo import AsyncMongoClient

from backend.config import get_settings
from backend.database.setup import init_database
from backend.services.agent_service import AgentService


async def main() -> None:
    settings = get_settings()
    if not settings.mongodb_uri or not settings.gemini_api_key:
        print("Set MONGODB_URI and GEMINI_API_KEY in backend/.env first.")
        return
    client = AsyncMongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    try:
        database = client[settings.mongodb_database]
        await init_database(database)
        agent = AgentService(database)
        conversation_id = None
        print("Type a message, or 'exit' to quit.")
        while (message := input("\nYou: ").strip()) != "exit":
            if not message:
                continue
            try:
                reply = await agent.send_message(message, conversation_id)
                conversation_id = reply["conversation_id"]
                print("\nAgent:", reply["message"])
            except Exception as exc:
                print("ERROR:", repr(exc), "| cause:", repr(exc.__cause__))
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
