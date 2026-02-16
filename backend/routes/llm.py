from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from backend.routes.internal_llm import LlmService
from backend.settings import get_settings

router = APIRouter(tags=["llm"])


class ResolveRequest(BaseModel):
    ocr: dict[str, Any]
    patient: dict[str, Any]


class ResolveResponse(BaseModel):
    fields: dict[str, Any]


@router.post("/llm/resolve", response_model=ResolveResponse)
def resolve(request: Request, req: ResolveRequest) -> ResolveResponse:
    try:
        result = LlmService(get_settings()).resolve_fields(req.ocr, req.patient)
        return ResolveResponse(fields=result["fields"])
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail=f"LLM resolve failed: {exc} (request_id={getattr(request.state, 'request_id', None)})",
        ) from exc
