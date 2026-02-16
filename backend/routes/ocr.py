from __future__ import annotations

import base64
import logging
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from backend.db.ai import DatabricksAIClient
from backend.db.client import DatabricksNotConfigured
from backend.models.pdf import OCRResponse
from backend.settings import get_settings

router = APIRouter(tags=["ocr"])
logger = logging.getLogger(__name__)


@router.post("/ocr/parse-document", response_model=OCRResponse)
async def parse_document(
    request: Request, file: UploadFile = File(...), doc_type: Optional[str] = Form(None)
) -> OCRResponse:
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    file_bytes = await file.read()
    pdf_b64 = base64.b64encode(file_bytes).decode("utf-8")

    try:
        parsed = DatabricksAIClient(get_settings()).ai_parse_document(pdf_b64)
        if doc_type:
            parsed = {"document_type": doc_type, **(parsed if isinstance(parsed, dict) else {"parsed": parsed})}
        return OCRResponse(parsed=parsed)
    except DatabricksNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("OCR failed", extra={"request_id": getattr(request.state, "request_id", None)})
        raise HTTPException(status_code=500, detail=f"OCR failed: {exc}") from exc
