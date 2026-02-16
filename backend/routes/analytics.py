from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Request

from backend.models.analytics import AnalyticsRequest, AnalyticsResponse
from backend.routes.internal_analytics import AnalyticsEngine

router = APIRouter(tags=["analytics"])
_simulated_cache: Optional[list[dict[str, Any]]] = None


@router.post("/analytics", response_model=AnalyticsResponse)
async def get_analytics(request: Request, payload: AnalyticsRequest) -> AnalyticsResponse:
    global _simulated_cache
    engine = AnalyticsEngine()
    try:
        if payload.use_simulated:
            if _simulated_cache is None:
                _simulated_cache = engine.generate_simulated_dataset(
                    num_records=payload.num_records,
                    days_back=payload.days_back,
                )
            events = _simulated_cache
            using_simulated = True
        elif payload.patient_table_data:
            events = engine.load_real_data_from_patient_table(payload.patient_table_data)
            using_simulated = False
        else:
            if _simulated_cache is None:
                _simulated_cache = engine.generate_simulated_dataset(
                    num_records=payload.num_records,
                    days_back=payload.days_back,
                )
            events = _simulated_cache
            using_simulated = True

        filtered_events = engine.filter_events(
            events=events,
            start_date=payload.start_date,
            end_date=payload.end_date,
            payers=payload.payers,
            request_types=payload.request_types,
            medication_filter=payload.medication_filter,
        )
        metrics = engine.compute_metrics(filtered_events)
        return AnalyticsResponse(
            kpis=metrics["kpis"],
            trends=metrics["trends"],
            denial_insights=metrics["denial_insights"],
            escalation_paths=metrics["escalation_paths"],
            outliers=metrics["outliers"],
            top_payers=metrics["top_payers"],
            top_medications=metrics["top_medications"],
            commonly_denied_types=metrics["commonly_denied_types"],
            commonly_denied_medications=metrics["commonly_denied_medications"],
            events_count=len(filtered_events),
            using_simulated=using_simulated,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail=f"Analytics failed: {exc} (request_id={getattr(request.state, 'request_id', None)})",
        ) from exc


@router.get("/analytics/metadata")
async def get_analytics_metadata() -> dict[str, list[str]]:
    return {
        "payers": AnalyticsEngine.PAYERS,
        "request_types": AnalyticsEngine.REQUEST_TYPES,
        "denial_reasons": AnalyticsEngine.DENIAL_REASONS,
        "escalation_levels": AnalyticsEngine.ESCALATION_LEVELS,
    }


@router.post("/analytics/refresh")
async def refresh_simulated_cache() -> dict[str, str]:
    global _simulated_cache
    _simulated_cache = None
    return {"status": "ok", "message": "Simulated cache cleared"}
