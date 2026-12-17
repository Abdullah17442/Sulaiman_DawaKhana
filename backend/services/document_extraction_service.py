"""Extract text from uploaded PDF and image documents."""

from io import BytesIO
from typing import Any

import httpx
import pytesseract
from google import genai
from google.genai import errors, types
from PIL import Image
from pypdf import PdfReader

from backend.gemini.client import (
    GeminiClientError,
    GeminiTimeoutError,
    GeminiUnavailableError,
)


class DocumentExtractionService:
    def __init__(
        self,
        gemini_api_key: str | None,
        gemini_model: str,
        timeout_ms: int = 20_000,
    ) -> None:
        self.gemini_api_key = gemini_api_key
        self.gemini_model = gemini_model
        self.timeout_ms = timeout_ms

    def _gemini_extract(self, data: bytes, content_type: str) -> str:
        if not self.gemini_api_key:
            raise RuntimeError("OCR engine is unavailable.")
        if self.timeout_ms <= 0:
            raise RuntimeError("OCR timeout must be a positive number.")
        try:
            with genai.Client(
                api_key=self.gemini_api_key,
                http_options=types.HttpOptions(timeout=self.timeout_ms),
            ) as client:
                response = client.models.generate_content(
                    model=self.gemini_model,
                    contents=[
                        "Extract all visible test-report text exactly. Preserve labels and values. "
                        "Return only the extracted text, with no diagnosis or commentary.",
                        types.Part.from_bytes(data=data, mime_type=content_type),
                    ],
                )
        except (httpx.TimeoutException, TimeoutError) as exc:
            raise GeminiTimeoutError() from exc
        except httpx.ConnectError as exc:
            raise GeminiUnavailableError() from exc
        except errors.APIError as exc:
            code = getattr(exc, "code", None)
            if code in {408, 504}:
                raise GeminiTimeoutError() from exc
            if code in {429, 500, 502, 503}:
                raise GeminiUnavailableError() from exc
            raise GeminiClientError() from exc
        return (response.text or "").strip()

    def extract_pdf(
        self,
        data: bytes,
        gemini_api_key: str | None = None,
    ) -> dict[str, Any]:
        if gemini_api_key:
            self.gemini_api_key = gemini_api_key
        reader = PdfReader(BytesIO(data))
        text = "\n\n".join(
            page.extract_text() or ""
            for page in reader.pages
        ).strip()
        method = "pdf_text"
        if not text:
            text = self._gemini_extract(data, "application/pdf")
            method = "ocr"
        return {
            "extracted_text": text,
            "source": {
                "page_count": len(reader.pages),
                "extraction_method": method,
            },
        }

    def extract_image(
        self,
        data: bytes,
        content_type: str,
    ) -> dict[str, Any]:
        try:
            image = Image.open(BytesIO(data))
            image.verify()
            image = Image.open(BytesIO(data)).convert("RGB")
            text = pytesseract.image_to_string(image).strip()
            method = "ocr"
        except pytesseract.TesseractNotFoundError as exc:
            text = self._gemini_extract(data, content_type)
            method = "ocr"
        except Exception as exc:
            if isinstance(exc, RuntimeError):
                raise
            raise ValueError("The uploaded image could not be decoded.") from exc
        return {
            "extracted_text": text,
            "source": {
                "page_count": 1,
                "extraction_method": method,
            },
        }
