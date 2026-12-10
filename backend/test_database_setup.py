import unittest
from unittest.mock import AsyncMock, MagicMock

from backend.database.schema import COLLECTION_INDEXES, COLLECTION_VALIDATORS
from backend.database.setup import DATABASE_NAME, init_database


def make_fake_db(existing: list[str]) -> MagicMock:
    db = MagicMock()
    db.list_collection_names = AsyncMock(return_value=existing)
    db.create_collection = AsyncMock()
    db.command = AsyncMock()
    collections: dict[str, MagicMock] = {}

    def get_collection(name: str) -> MagicMock:
        if name not in collections:
            collection = MagicMock()
            collection.create_index = AsyncMock()
            collections[name] = collection
        return collections[name]

    db.__getitem__.side_effect = get_collection
    db.collections = collections
    return db


class SchemaDefinitionTests(unittest.TestCase):
    def test_defines_exactly_the_four_baseline_collections(self) -> None:
        expected = {"conversations", "messages", "predictions", "uploaded_files"}
        self.assertEqual(set(COLLECTION_VALIDATORS), expected)
        self.assertEqual(set(COLLECTION_INDEXES), expected)

    def test_database_name_matches_db_structure(self) -> None:
        self.assertEqual(DATABASE_NAME, "covid_ai_chatbot")

    def test_required_fields_match_db_structure(self) -> None:
        expected = {
            "conversations": {"conversation_id", "created_at", "updated_at"},
            "messages": {
                "message_id",
                "conversation_id",
                "role",
                "content",
                "message_type",
                "created_at",
            },
            "predictions": {
                "prediction_id",
                "input_type",
                "model_name",
                "prediction",
                "created_at",
            },
            "uploaded_files": {
                "file_id",
                "filename",
                "content_type",
                "file_size",
                "storage_type",
                "created_at",
            },
        }
        for name, fields in expected.items():
            schema = COLLECTION_VALIDATORS[name]["$jsonSchema"]
            self.assertEqual(set(schema["required"]), fields, name)

    def test_enumerations_match_db_structure(self) -> None:
        def props(name: str) -> dict:
            return COLLECTION_VALIDATORS[name]["$jsonSchema"]["properties"]

        self.assertEqual(props("messages")["role"]["enum"], ["user", "assistant"])
        self.assertEqual(
            props("messages")["message_type"]["enum"],
            ["text", "prediction", "guidance"],
        )
        self.assertEqual(props("predictions")["input_type"]["enum"], ["image", "text"])
        self.assertEqual(
            props("uploaded_files")["storage_type"]["enum"],
            ["temporary", "gridfs"],
        )

    def test_confidence_is_optional_fraction(self) -> None:
        confidence = COLLECTION_VALIDATORS["predictions"]["$jsonSchema"]["properties"][
            "confidence"
        ]
        self.assertIn("null", confidence["bsonType"])
        self.assertEqual((confidence["minimum"], confidence["maximum"]), (0, 1))

    def test_unique_indexes_on_application_ids(self) -> None:
        expected = {
            "conversations": "conversation_id",
            "messages": "message_id",
            "predictions": "prediction_id",
            "uploaded_files": "file_id",
        }
        for name, field in expected.items():
            unique = [i for i in COLLECTION_INDEXES[name] if i.get("unique")]
            self.assertEqual(len(unique), 1, name)
            self.assertEqual(unique[0]["keys"], [(field, 1)], name)


class InitDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_creates_missing_collections_with_validators(self) -> None:
        db = make_fake_db(existing=[])

        await init_database(db)

        created = {c.args[0]: c.kwargs for c in db.create_collection.await_args_list}
        self.assertEqual(set(created), set(COLLECTION_VALIDATORS))
        for name, kwargs in created.items():
            self.assertEqual(kwargs["validator"], COLLECTION_VALIDATORS[name])
            self.assertEqual(kwargs["validationLevel"], "strict")
            self.assertEqual(kwargs["validationAction"], "error")
        db.command.assert_not_awaited()

    async def test_updates_validators_of_existing_collections(self) -> None:
        db = make_fake_db(existing=["messages"])

        await init_database(db)

        created = {c.args[0] for c in db.create_collection.await_args_list}
        self.assertNotIn("messages", created)
        db.command.assert_awaited_once_with(
            {
                "collMod": "messages",
                "validator": COLLECTION_VALIDATORS["messages"],
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )

    async def test_creates_every_index(self) -> None:
        db = make_fake_db(existing=[])

        await init_database(db)

        for name, indexes in COLLECTION_INDEXES.items():
            calls = db.collections[name].create_index.await_args_list
            self.assertEqual(len(calls), len(indexes), name)
            for call, index in zip(calls, indexes):
                self.assertEqual(call.args[0], index["keys"])
                self.assertEqual(call.kwargs["name"], index["name"])
                self.assertEqual(call.kwargs["unique"], index.get("unique", False))


if __name__ == "__main__":
    unittest.main()
