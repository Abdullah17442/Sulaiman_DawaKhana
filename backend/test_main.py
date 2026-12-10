import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import HTTPException
from pymongo.errors import ServerSelectionTimeoutError

from backend.main import ping_db


class PingDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_success_when_mongodb_ping_succeeds(self) -> None:
        client = SimpleNamespace(admin=SimpleNamespace(command=AsyncMock()))
        request = SimpleNamespace(
            app=SimpleNamespace(state=SimpleNamespace(mongodb_client=client))
        )

        result = await ping_db(request)

        self.assertEqual(
            result,
            {"ok": True, "message": "Connection established"},
        )
        client.admin.command.assert_awaited_once_with("ping")

    async def test_returns_service_unavailable_when_mongodb_ping_fails(self) -> None:
        client = SimpleNamespace(
            admin=SimpleNamespace(
                command=AsyncMock(
                    side_effect=ServerSelectionTimeoutError("connection timed out")
                )
            )
        )
        request = SimpleNamespace(
            app=SimpleNamespace(state=SimpleNamespace(mongodb_client=client))
        )

        with self.assertRaises(HTTPException) as error:
            await ping_db(request)

        self.assertEqual(error.exception.status_code, 503)
        self.assertEqual(error.exception.detail, "MongoDB is unreachable")
