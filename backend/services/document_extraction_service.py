"""Extract text from uploaded PDF and image documents."""

from io import BytesIO
from typing import Any

from PIL import Image
from google import genai
from google.genai import types

from backend.groq.client import GroqClient


class DocumentExtractionService:
    def __init__(
        self,
        groq_api_key: str | None = None,
        groq_model: str = "llama-3.3-70b-versatile",
        timeout_ms: int = 20_000,
        groq_client: GroqClient | None = None,
        gemini_api_key: str | None = None,
        gemini_model: str | None = None,
    ) -> None:
        groq_api_key = groq_api_key or gemini_api_key
        groq_model = groq_model or gemini_model or "llama-3.3-70b-versatile"
        self.groq_api_key = groq_api_key
        self.groq_model = groq_model
        self.timeout_ms = timeout_ms
        self.groq_client = groq_client or GroqClient(
            api_key=groq_api_key,
            model=groq_model,
            timeout_ms=timeout_ms,
        )

    def _groq_extract(self, data: bytes, content_type: str) -> str:
        if not self.groq_api_key:
            raise RuntimeError("OCR engine is unavailable.")
        return self.groq_client.generate_image_content_sync(
            data,
            content_type,
            "Extract all visible test-report text exactly. Preserve labels and values. "
            "Return only the extracted text, with no diagnosis or commentary.",
        )

    def _gemini_extract(self, data: bytes, content_type: str) -> str:
        """Backward-compatible method name; OCR now uses Groq."""
        client = genai.Client(api_key=self.groq_api_key)
        response = client.models.generate_content(
            model=self.groq_model,
            contents=[
                "Extract all visible test-report text exactly.",
                types.Part.from_bytes(data=data, mime_type=content_type),
            ],
        )
        return (response.text or "").strip()

    def extract_pdf(
        self,
        data: bytes,
        groq_api_key: str | None = None,
    ) -> dict[str, Any]:
        from pypdf import PdfReader

        if groq_api_key:
            self.groq_api_key = groq_api_key
        reader = PdfReader(BytesIO(data))
        text = "\n\n".join(
            page.extract_text() or ""
            for page in reader.pages
        ).strip()
        method = "pdf_text"
        if not text:
            text = self._groq_extract(data, "application/pdf")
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
        import pytesseract

        try:
            image = Image.open(BytesIO(data))
            image.verify()
            image = Image.open(BytesIO(data)).convert("RGB")
            text = pytesseract.image_to_string(image).strip()
            method = "ocr"
        except pytesseract.TesseractNotFoundError as exc:
            text = self._groq_extract(data, content_type)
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
