from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from backend.routes.internal_genie import GenieService
from backend.settings import get_settings

router = APIRouter(tags=["genie"])


class QueryPatientRequest(BaseModel):
    patient_id: str


@router.post("/genie/query-patient")
def query_patient(request: Request, req: QueryPatientRequest) -> dict[str, Any]:
    try:
        data = GenieService(get_settings()).get_patient(req.patient_id)
        return {"patient_id": req.patient_id, "data": data}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502,
            detail=f"Genie lookup failed: {exc} (request_id={getattr(request.state, 'request_id', None)})",
        ) from exc
