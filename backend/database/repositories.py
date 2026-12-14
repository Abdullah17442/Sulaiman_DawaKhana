"""MongoDB repository skeletons for application collections."""

from typing import Any, Iterable


class MongoRepository:
    def __init__(self, database: Any, collection_name: str) -> None:
        self.database = database
        self.collection = database[collection_name]

    async def find_by_application_id(
        self, id_field: str, application_id: str
    ) -> dict[str, Any] | None:
        result = self.collection.find_one({id_field: application_id})
        return await result if hasattr(result, "__await__") else result

    async def insert(self, document: dict[str, Any]) -> dict[str, Any]:
        result = self.collection.insert_one(document)
        if hasattr(result, "__await__"):
            result = await result
        document["_id"] = result.inserted_id
        return document

    async def delete_by_application_id(
        self, id_field: str, application_id: str
    ) -> bool:
        result = self.collection.delete_one({id_field: application_id})
        if hasattr(result, "__await__"):
            result = await result
        return bool(result.deleted_count)


class ConversationRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "conversations")

    async def touch(self, conversation_id: str, updated_at: Any) -> None:
        result = self.collection.update_one(
            {"conversation_id": conversation_id},
            {"$set": {"updated_at": updated_at}},
        )
        if hasattr(result, "__await__"):
            await result

    async def list_all(self) -> list[dict[str, Any]]:
        cursor = self.collection.find({}).sort("updated_at", -1)
        result = cursor.to_list(length=None)
        if hasattr(result, "__await__"):
            return await result
        return list(result)


class MessageRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "messages")

    async def list_for_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", 1)
        result = cursor.to_list(length=None)
        if hasattr(result, "__await__"):
            return await result
        return list(result)

    async def delete_for_conversation(self, conversation_id: str) -> int:
        result = self.collection.delete_many({"conversation_id": conversation_id})
        if hasattr(result, "__await__"):
            result = await result
        return int(result.deleted_count)


class PredictionRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "predictions")

    async def list_for_conversation(
        self, conversation_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", -1)
        result = cursor.to_list(length=None)
        if hasattr(result, "__await__"):
            return await result
        return list(result)

    async def delete_for_conversation(self, conversation_id: str) -> int:
        result = self.collection.delete_many({"conversation_id": conversation_id})
        if hasattr(result, "__await__"):
            result = await result
        return int(result.deleted_count)


class UploadedFileRepository(MongoRepository):
    def __init__(self, database: Any) -> None:
        super().__init__(database, "uploaded_files")

    async def delete_for_conversation(self, conversation_id: str) -> int:
        result = self.collection.delete_many({"conversation_id": conversation_id})
        if hasattr(result, "__await__"):
            result = await result
        return int(result.deleted_count)


MongoDBRepository = MongoRepository
