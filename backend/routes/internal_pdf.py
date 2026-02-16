from __future__ import annotations

import io
import json
import logging
from datetime import datetime, timezone
from typing import Any

from PyPDFForm import PdfWrapper

from backend.db.ai import DatabricksAIClient
from backend.settings import Settings

logger = logging.getLogger(__name__)


class PdfService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        if not settings.uc_volume_path:
            raise RuntimeError("UC_VOLUME_PATH is not configured. Set it in app.yaml or local .env.")
        self.volume_path = settings.uc_volume_path.rstrip("/")
        self._ai_client = DatabricksAIClient(settings)

    @staticmethod
    def get_form_fields(pdf_bytes: bytes) -> dict[str, Any]:
        try:
            wrapper = PdfWrapper(io.BytesIO(pdf_bytes))
            if hasattr(wrapper, "schema"):
                return wrapper.schema or {}
            if hasattr(wrapper, "elements"):
                return {name: {} for name in wrapper.elements.keys()}
            return {}
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to extract form fields: %s", exc)
            return {}

    @staticmethod
    def _normalize_fields(values: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, value in values.items():
            out[key] = "Yes" if isinstance(value, bool) and value else ("Off" if isinstance(value, bool) else value)
        return out

    @classmethod
    def fill_pdf(cls, original_bytes: bytes, field_values: dict[str, Any]) -> bytes:
        if not field_values:
            logger.warning("No field values provided for PDF fill; returning original bytes.")
            return original_bytes
        mapped = cls._normalize_fields(field_values)
        wrapper = PdfWrapper(io.BytesIO(original_bytes)).fill(mapped)
        try:
            return wrapper.flatten().read()  # type: ignore[attr-defined]
        except Exception:
            return wrapper.read()

    def upload_pdf(self, filled_bytes: bytes) -> str:
        file_id = datetime.now(tz=timezone.utc).strftime("%Y%m%d%H%M%S%f")
        out_path = self.get_path(file_id)
        self._ai_client.upload_to_volume(out_path, filled_bytes)
        return file_id

    def fill_and_save(self, original_bytes: bytes, field_values: dict[str, Any]) -> str:
        filled = self.fill_pdf(original_bytes, field_values)
        return self.upload_pdf(filled)

    def get_path(self, file_id: str) -> str:
        return f"{self.volume_path}/{file_id}.pdf"

    def download_bytes(self, file_id: str) -> bytes:
        return self._ai_client.download_from_volume(self.get_path(file_id))
