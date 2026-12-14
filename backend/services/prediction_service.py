"""Coordinates independent image/text inference and prediction persistence."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from PIL import Image

from backend.database.repositories import (
    ConversationRepository,
    PredictionRepository,
    UploadedFileRepository,
)
from backend.models.model_router import AIModelRouter
from backend.preprocessing.image_preprocessing import preprocess_image
from backend.preprocessing.text_preprocessing import preprocess_text


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def guidance_for(model_type: str, prediction: str) -> str:
    common = (
        "This result is research-model decision support, not a confirmed diagnosis "
        "or a substitute for professional medical care."
    )
    if model_type == "text":
        return (
            f"The text model indicates {prediction}. The model can miss positive cases; "
            f"use an RT-PCR test and consult a qualified healthcare professional. {common}"
        )
    return (
        f"The image model indicates {prediction}. Imaging findings must be interpreted "
        f"by a qualified clinician, and this result cannot replace clinical assessment. {common}"
    )


class PredictionService:
    def __init__(
        self,
        database: Any | None = None,
        router: AIModelRouter | None = None,
    ) -> None:
        self.database = database
        self.router = router or AIModelRouter()
        self.conversations = ConversationRepository(database) if database is not None else None
        self.predictions = PredictionRepository(database) if database is not None else None
        self.uploaded_files = UploadedFileRepository(database) if database is not None else None

    async def _ensure_conversation(self, conversation_id: str | None) -> str:
        conversation_id = conversation_id or f"conv_{uuid4().hex}"
        if self.conversations is not None:
            existing = await self.conversations.find_by_application_id(
                "conversation_id", conversation_id
            )
            if existing is None:
                now = utc_now()
                await self.conversations.insert(
                    {
                        "conversation_id": conversation_id,
                        "created_at": now,
                        "updated_at": now,
                    }
                )
            else:
                await self.conversations.touch(conversation_id, utc_now())
        return conversation_id

    async def _persist_prediction(
        self,
        conversation_id: str,
        model_type: str,
        prediction: str,
        confidence: float,
        guidance: str,
    ) -> dict[str, Any]:
        prediction_id = f"pred_{uuid4().hex}"
        created_at = utc_now()
        result = {
            "prediction_id": prediction_id,
            "conversation_id": conversation_id,
            "model_type": model_type,
            "model_name": f"covid_{model_type}_model",
            "prediction": prediction,
            "confidence": confidence,
            "guidance": guidance,
            "created_at": created_at,
        }
        if self.predictions is not None:
            await self.predictions.insert(
                {
                    "prediction_id": prediction_id,
                    "conversation_id": conversation_id,
                    "input_type": model_type,
                    "model_name": f"covid_{model_type}_model",
                    "prediction": prediction,
                    "confidence": confidence,
                    "guidance": guidance,
                    "created_at": created_at,
                }
            )
        return result

    async def predict_text(
        self,
        text: str | None,
        conversation_id: str | None = None,
        features: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        conversation_id = await self._ensure_conversation(conversation_id)
        processed = preprocess_text(text=text, **(features or {}))
        prediction, confidence = self.router.predict_text(processed)
        guidance = guidance_for("text", prediction)
        result = await self._persist_prediction(
            conversation_id,
            "text",
            prediction,
            confidence,
            guidance,
        )
        return result

    async def predict_image(
        self,
        image_bytes: bytes,
        content_type: str,
        conversation_id: str | None = None,
        filename: str | None = None,
    ) -> dict[str, Any]:
        conversation_id = await self._ensure_conversation(conversation_id)
        image = preprocess_image(image_bytes)
        if self.uploaded_files is not None:
            await self.uploaded_files.insert(
                {
                    "file_id": f"file_{uuid4().hex}",
                    "conversation_id": conversation_id,
                    "filename": filename or "upload",
                    "content_type": content_type,
                    "file_size": len(image_bytes),
                    "storage_type": "temporary",
                    "storage_reference": None,
                    "created_at": utc_now(),
                }
            )
        prediction, confidence = self.router.predict_image(image)
        guidance = guidance_for("image", prediction)
        return await self._persist_prediction(
            conversation_id,
            "image",
            prediction,
            confidence,
            guidance,
        )
