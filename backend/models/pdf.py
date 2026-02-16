from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class OCRResponse(BaseModel):
    parsed: dict[str, Any]


class FillRequest(BaseModel):
    file_base64: str
    fields: dict[str, Any]


class FillResponse(BaseModel):
    file_id: str
    download_url: str


class FillFormRequest(BaseModel):
    file_base64: str
    fields: dict[str, Any]
