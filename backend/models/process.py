from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class StartResponse(BaseModel):
    task_id: str


class ProcessStatusResponse(BaseModel):
    status: str
    error: Optional[str] = None
    result: Optional[dict[str, Any]] = None


class ConfirmUploadRequest(BaseModel):
    filled_pdf_base64: str


class ConfirmUploadResponse(BaseModel):
    file_id: str
    download_url: str


class ProcessFormResponse(BaseModel):
    ocr: dict[str, Any]
    patient: dict[str, Any]
    fields: dict[str, Any]
    file_id: str
    download_url: str
