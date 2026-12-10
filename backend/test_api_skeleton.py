import unittest

import httpx

from backend.main import app


class APISkeletonTests(unittest.IsolatedAsyncioTestCase):
    async def test_health_endpoint_uses_contract_envelope(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "data": {
                    "status": "ok",
                    "service": "covid-ai-chatbot-api",
                }
            },
        )

    async def test_text_request_validation_uses_error_envelope(self) -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post("/api/v1/predict/text", json={"text": ""})

        self.assertEqual(response.status_code, 422)
        body = response.json()
        self.assertEqual(body["error"]["code"], "SCHEMA_VALIDATION_ERROR")


if __name__ == "__main__":
    unittest.main()
