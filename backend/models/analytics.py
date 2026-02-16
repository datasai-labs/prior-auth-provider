from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class AnalyticsRequest(BaseModel):
    use_simulated: bool = True
    num_records: int = 1000
    days_back: int = 90
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    payers: Optional[list[str]] = None
    request_types: Optional[list[str]] = None
    medication_filter: Optional[str] = None
    patient_table_data: Optional[dict[str, Any]] = None


class AnalyticsResponse(BaseModel):
    kpis: dict[str, Any]
    trends: list[dict[str, Any]]
    denial_insights: list[dict[str, Any]]
    escalation_paths: list[dict[str, Any]]
    outliers: list[dict[str, Any]]
    top_payers: list[dict[str, Any]]
    top_medications: list[dict[str, Any]]
    commonly_denied_types: list[dict[str, Any]]
    commonly_denied_medications: list[dict[str, Any]]
    events_count: int
    using_simulated: bool
