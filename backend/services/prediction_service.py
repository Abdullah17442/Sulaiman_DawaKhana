"""Skeleton for independent image and text prediction workflows."""

from typing import Any


class PredictionService:
    async def predict_text(
        self, text: str, conversation_id: str | None = None
    ) -> dict[str, Any]:
        raise NotImplementedError("Text prediction pipeline is not initialized")

    async def predict_image(
        self,
        image_bytes: bytes,
        content_type: str,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError("Image prediction pipeline is not initialized")
