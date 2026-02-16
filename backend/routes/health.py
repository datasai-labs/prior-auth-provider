from __future__ import annotations

from fastapi import APIRouter

from backend.models.common import HealthResponse
from backend.settings import get_settings

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", configured=settings.configured, catalog=settings.databricks_catalog)
