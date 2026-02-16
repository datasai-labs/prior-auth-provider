from __future__ import annotations

import base64
import binascii
import logging
import time
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from backend.core.resilience import PDFValidationError, validate_field_confidence, validate_pdf
from backend.core.task_manager import create_task, get_status, update_task_result
from backend.models.process import (
    ConfirmUploadRequest,
    ConfirmUploadResponse,
    ProcessFormResponse,
    ProcessStatusResponse,
    StartResponse,
)
from backend.routes.internal_genie import GenieService
from backend.routes.internal_llm import LlmService
from backend.routes.internal_pdf import PdfService
from backend.settings import get_settings

router = APIRouter(tags=["process"])
logger = logging.getLogger(__name__)


def _extract_values(fields: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for field_name, field_data in fields.items():
        if isinstance(field_data, dict) and "value" in field_data:
            out[field_name] = field_data["value"]
        else:
            out[field_name] = field_data
    return out


def _run_pipeline(*, original_bytes: bytes, patient_id: str, task_id: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    pdf_b64 = base64.b64encode(original_bytes).decode("utf-8")
    pdf_service = PdfService(settings)
    db_ai = pdf_service._ai_client
    genie = GenieService(settings)
    llm = LlmService(settings)

    pdf_form_fields = PdfService.get_form_fields(original_bytes)
    ocr = db_ai.ai_parse_document(pdf_b64)
    if task_id:
        update_task_result(task_id, {"ocr": ocr}, status="running")

    patient = genie.get_patient(patient_id)
    if isinstance(patient, dict) and isinstance(patient.get("columns"), list) and isinstance(patient.get("rows"), list):
        patient_table = patient
    else:
        patient_table = {
            "columns": [],
            "rows": [],
            "genie_text": (patient or {}).get("genie_text") if isinstance(patient, dict) else None,
            "sql": (patient or {}).get("sql") if isinstance(patient, dict) else None,
        }
    if task_id:
        update_task_result(task_id, {"patient_table": patient_table}, status="running")

    medical_columns = [col for col in patient_table.get("columns", []) if str(col).startswith("mh_")]
    medical_history_rows: list[dict[str, Any]] = []
    if medical_columns:
        for row in patient_table.get("rows", []):
            if not isinstance(row, list):
                continue
            row_dict = dict(zip(patient_table.get("columns", []), row))
            medical_row = {col: row_dict.get(col) for col in medical_columns}
            if any(value is not None and value != "" for value in medical_row.values()):
                medical_history_rows.append(medical_row)

    ocr_enriched = {"ocr_content": ocr, "pdf_fields": pdf_form_fields}
    resolved = llm.resolve_fields(ocr_enriched, patient)
    fields = resolved["fields"]

    validation_result = validate_field_confidence(
        fields,
        confidence_threshold=0.7,
        required_fields=["Member Name", "Insurance ID#", "Date of Birth", "Provider Name"],
    )
    validation_summary = {
        "is_valid": validation_result.is_valid,
        "needs_review": validation_result.needs_review,
        "warnings": validation_result.warnings,
        "errors": validation_result.errors,
        "low_confidence_count": len(validation_result.low_confidence_fields),
        "low_confidence_fields": validation_result.low_confidence_fields,
    }
    if task_id:
        update_task_result(task_id, {"fields": fields, "validation": validation_summary}, status="running")

    field_values = _extract_values(fields)
    filled_pdf_b64: str | None = None
    preview_notice: str | None = None
    if field_values:
        filled_bytes = PdfService.fill_pdf(original_bytes, field_values)
        filled_pdf_b64 = base64.b64encode(filled_bytes).decode("utf-8")
    else:
        # Keep the confirm-upload flow usable even when LLM mapping returns no fields.
        filled_pdf_b64 = base64.b64encode(original_bytes).decode("utf-8")
        preview_notice = "No mapped field values were produced. Preview contains the original PDF."
        validation_summary["warnings"] = list(validation_summary.get("warnings", [])) + [preview_notice]

    return {
        "ocr": ocr,
        "patient_table": patient_table,
        "medical_history_rows": medical_history_rows,
        "fields": fields,
        "validation": validation_summary,
        "filled_pdf_preview": filled_pdf_b64,
        "preview_notice": preview_notice,
        "file_id": None,
        "download_url": None,
    }


@router.post("/process-form", response_model=ProcessFormResponse)
async def process_form(request: Request, file: UploadFile = File(...), patient_id: str = Form(...)) -> ProcessFormResponse:
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    original_bytes = await file.read()
    try:
        validate_pdf(original_bytes)
        t0 = time.time()
        result = _run_pipeline(original_bytes=original_bytes, patient_id=patient_id)
        logger.info("process-form completed in %.2fs", time.time() - t0)
        filled_pdf = result.get("filled_pdf_preview")
        if not filled_pdf:
            raise HTTPException(status_code=500, detail="Could not generate filled PDF")
        service = PdfService(get_settings())
        file_id = service.upload_pdf(base64.b64decode(filled_pdf))
        return ProcessFormResponse(
            ocr=result["ocr"],
            patient=result["patient_table"],
            fields=result["fields"],
            file_id=file_id,
            download_url=f"/api/pdf/download/{file_id}",
        )
    except PDFValidationError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid PDF file: {exc}") from exc
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("process-form failed", extra={"request_id": getattr(request.state, "request_id", None)})
        raise HTTPException(status_code=500, detail=f"Process failed: {exc}") from exc


@router.post("/process-form/start", response_model=StartResponse)
async def start(file: UploadFile = File(...), patient_id: str = Form(...)) -> StartResponse:
    filename = (file.filename or "").strip()
    if filename and not filename.lower().endswith(".pdf"):
        logger.warning("start rejected non-pdf extension: filename=%s content_type=%s", filename, file.content_type)
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    original_bytes = await file.read()
    try:
        validate_pdf(original_bytes)
    except PDFValidationError as exc:
        logger.warning(
            "start rejected invalid pdf: filename=%s content_type=%s reason=%s",
            filename or "<empty>",
            file.content_type,
            exc,
        )
        raise HTTPException(status_code=400, detail=f"Invalid PDF file: {exc}") from exc

    def work() -> dict[str, Any]:
        return _run_pipeline(original_bytes=original_bytes, patient_id=patient_id, task_id=task_id)

    task_id = create_task(work)
    return StartResponse(task_id=task_id)


@router.get("/process-form/status/{task_id}", response_model=ProcessStatusResponse)
def status(task_id: str) -> ProcessStatusResponse:
    info = get_status(task_id)
    return ProcessStatusResponse(status=info.status, error=info.error, result=info.result)


@router.post("/process-form/confirm-upload", response_model=ConfirmUploadResponse)
def confirm_upload(request: Request, req: ConfirmUploadRequest) -> ConfirmUploadResponse:
    try:
        if not req.filled_pdf_base64.strip():
            raise HTTPException(status_code=400, detail="Filled PDF payload is empty.")
        filled_bytes = base64.b64decode(req.filled_pdf_base64, validate=True)
        if not filled_bytes:
            raise HTTPException(status_code=400, detail="Filled PDF payload is empty.")
        validate_pdf(filled_bytes)
        service = PdfService(get_settings())
        file_id = service.upload_pdf(filled_bytes)
        return ConfirmUploadResponse(file_id=file_id, download_url=f"/api/pdf/download/{file_id}")
    except binascii.Error as exc:
        raise HTTPException(status_code=400, detail=f"Invalid base64 payload: {exc}") from exc
    except PDFValidationError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid PDF payload: {exc}") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("confirm-upload failed", extra={"request_id": getattr(request.state, "request_id", None)})
        raise HTTPException(status_code=500, detail=f"Upload failed: {exc}") from exc
