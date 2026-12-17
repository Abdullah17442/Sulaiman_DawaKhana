import asyncio
import logging
from pathlib import PurePath
from uuid import uuid4

from fastapi import APIRouter, File, Form, Request, UploadFile
from pymongo.errors import PyMongoError

from backend.api.errors import api_error
from backend.config import get_settings
from backend.gemini.client import GeminiClientError
from backend.services.chat_service import ChatService
from backend.services.document_extraction_service import DocumentExtractionService


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])

ACCEPTED_DOCUMENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}


@router.post("/extract")
async def extract_document(
    file: UploadFile = File(...),
    conversation_id: str | None = Form(default=None),
    http_request: Request = None,
):
    if file.content_type not in ACCEPTED_DOCUMENT_TYPES:
        return api_error(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Only PDF, JPEG, PNG, and WebP documents are supported.",
        )

    data = await file.read(get_settings().max_document_size_bytes + 1)
    if len(data) > get_settings().max_document_size_bytes:
        return api_error(
            413,
            "FILE_TOO_LARGE",
            "The uploaded document exceeds the maximum allowed size.",
        )

    filename = PurePath(file.filename or "document").name
    try:
        settings = get_settings()
        service = DocumentExtractionService(
            gemini_api_key=settings.gemini_api_key,
            gemini_model=settings.gemini_model,
            timeout_ms=settings.gemini_timeout_ms,
        )
        if file.content_type == "application/pdf":
            extracted = await asyncio.to_thread(service.extract_pdf, data)
        else:
            extracted = await asyncio.to_thread(
                service.extract_image, data, file.content_type or ""
            )
    except GeminiClientError as exc:
        return api_error(exc.status_code, exc.api_code, exc.public_message)
    except RuntimeError as exc:
        return api_error(
            503,
            "AI_SERVICE_UNAVAILABLE",
            str(exc),
        )
    except ValueError as exc:
        return api_error(
            422,
            "DOCUMENT_UNREADABLE",
            str(exc),
        )

    document_id = f"doc_{uuid4().hex}"
    database = getattr(http_request.app.state, "mongodb_database", None)
    if database is not None:
        try:
            conversation_id = await ChatService(database=database).add_report(
                {
                    "file_id": document_id,
                    "conversation_id": conversation_id,
                    "filename": filename,
                    "content_type": file.content_type,
                    "file_size": len(data),
                    "storage_type": "temporary",
                    "storage_reference": None,
                    "extracted_text": extracted["extracted_text"],
                }
            )
        except PyMongoError:
            logger.exception("Could not save the uploaded test report")

    return {
        "data": {
            "document_id": document_id,
            "conversation_id": conversation_id,
            "extracted_text": extracted["extracted_text"],
            "source": {
                "filename": filename,
                "content_type": file.content_type,
                "file_size": len(data),
                **extracted["source"],
            },
        }
    }
