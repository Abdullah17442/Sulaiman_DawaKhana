from fastapi import APIRouter, File, UploadFile

from backend.api.errors import api_error
from backend.config import get_settings
from backend.schemas.prediction import TextPredictionRequest

router = APIRouter(prefix="/predict", tags=["prediction"])


@router.post("/text")
async def predict_text(request: TextPredictionRequest):
    return api_error(
        503,
        "AI_SERVICE_UNAVAILABLE",
        "The text prediction pipeline is not initialized.",
    )


@router.post("/image")
async def predict_image(
    file: UploadFile = File(...),
    conversation_id: str | None = None,
):
    accepted_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in accepted_types:
        return api_error(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Only JPEG, PNG, and WebP images are supported.",
        )

    size = file.size
    if size is None:
        data = await file.read(get_settings().max_image_size_bytes + 1)
        size = len(data)
        await file.seek(0)
    if size > get_settings().max_image_size_bytes:
        return api_error(
            413,
            "FILE_TOO_LARGE",
            "The uploaded image exceeds the maximum allowed size.",
        )

    return api_error(
        503,
        "AI_SERVICE_UNAVAILABLE",
        "The image prediction pipeline is not initialized.",
    )
