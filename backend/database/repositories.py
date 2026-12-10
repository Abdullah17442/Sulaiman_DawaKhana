"""MongoDB repository skeletons for application collections."""

from typing import Any, Iterable


class MongoRepository:
    def __init__(self, database: Any, collection_name: str) -> None:
        self.database = database
        self.collection = database[collection_name]

    async def find_by_application_id(
        self, id_field: str, application_id: str
    ) -> dict[str, Any] | None:
        return await self.collection.find_one({id_field: application_id})

    async def insert(self, document: dict[str, Any]) -> dict[str, Any]:
        result = await self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return document

    async def delete_by_application_id(
        self, id_field: str, application_id: str
    ) -> bool:
        result = await self.collection.delete_one({id_field: application_id})
        return bool(result.deleted_count)


class ConversationRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "conversations")


class MessageRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "messages")

    async def list_for_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", 1)
        return await cursor.to_list(length=None)


class PredictionRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "predictions")

    async def list_for_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", -1)
        return await cursor.to_list(length=None)


class UploadedFileRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "uploaded_files")


MongoDBRepository = MongoRepository
