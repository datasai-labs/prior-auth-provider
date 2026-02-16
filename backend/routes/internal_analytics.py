from __future__ import annotations

import logging
import random
from datetime import datetime, timedelta
from typing import Any, Optional

logger = logging.getLogger(__name__)


class AnalyticsEngine:
    DENIAL_REASONS = [
        "missing clinical documentation",
        "not medically necessary",
        "step therapy not met",
        "prior therapy required",
        "out of network",
        "non-covered benefit",
        "incorrect coding",
        "dosage exceeds plan limit",
        "duplicate request",
    ]
    REQUEST_TYPES = ["drug", "procedure", "imaging", "DME", "therapy"]
    PAYERS = ["UnitedHealthcare", "Aetna", "Anthem", "Cigna", "Humana", "BlueCross BlueShield"]
    MEDICATIONS_SERVICES = [
        "Infliximab Injection",
        "Adalimumab",
        "Etanercept",
        "MRI Brain with Contrast",
        "Total Knee Arthroplasty",
        "CT Scan Abdomen",
        "Physical Therapy",
        "Home Oxygen",
        "Wheelchair",
        "Insulin Pump",
    ]
    ESCALATION_LEVELS = ["peer_to_peer", "medical_director", "appeals", "external_review"]

    def generate_simulated_dataset(self, num_records: int = 1000, days_back: int = 90) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)

        for i in range(num_records):
            submitted_at = start_date + timedelta(seconds=random.randint(0, int((end_date - start_date).total_seconds())))
            rand = random.random()
            if rand < 0.75:
                decision = "approved"
                denial_reason = None
                decision_hours = random.randint(4, 72)
            elif rand < 0.90:
                decision = "denied"
                denial_reason = random.choice(self.DENIAL_REASONS)
                decision_hours = random.randint(24, 120)
            else:
                decision = "pended"
                denial_reason = None
                decision_hours = random.randint(48, 168)

            decision_at = submitted_at + timedelta(hours=decision_hours)
            escalated = False
            escalation_level = None
            escalation_outcome = None
            if decision in ["denied", "pended"] and random.random() < 0.30:
                escalated = True
                escalation_level = random.choice(self.ESCALATION_LEVELS)
                if random.random() < 0.35:
                    escalation_outcome = "approved"
                elif random.random() < 0.75:
                    escalation_outcome = "denied"
                else:
                    escalation_outcome = "pending"

            requires_manual_review = decision == "pended" or (decision == "approved" and random.random() < 0.15)
            payer = random.choice(self.PAYERS)
            request_type = random.choice(self.REQUEST_TYPES)
            medication_or_service = random.choice(self.MEDICATIONS_SERVICES)

            if request_type == "drug":
                estimated_cost = random.uniform(5000, 50000)
            elif request_type == "procedure":
                estimated_cost = random.uniform(10000, 100000)
            elif request_type == "imaging":
                estimated_cost = random.uniform(500, 5000)
            else:
                estimated_cost = random.uniform(1000, 20000)

            units_requested = random.randint(1, 100)
            units_approved = units_requested if decision == "approved" else (
                random.randint(1, units_requested) if random.random() < 0.3 else None
            )

            events.append(
                {
                    "request_id": f"AUTH{100000 + i}",
                    "patient_id": f"PAT{10000 + random.randint(0, 5000)}",
                    "payer": payer,
                    "request_type": request_type,
                    "medication_or_service": medication_or_service,
                    "submitted_at": submitted_at.isoformat(),
                    "decision_at": decision_at.isoformat(),
                    "decision": decision,
                    "denial_reason": denial_reason,
                    "escalated": escalated,
                    "escalation_level": escalation_level,
                    "escalation_outcome": escalation_outcome,
                    "requires_manual_review": requires_manual_review,
                    "estimated_cost": round(estimated_cost, 2),
                    "units_requested": units_requested,
                    "units_approved": units_approved,
                }
            )
        return events

    def compute_metrics(self, events: list[dict[str, Any]]) -> dict[str, Any]:
        if not events:
            return {
                "kpis": {},
                "trends": [],
                "denial_insights": [],
                "escalation_paths": [],
                "outliers": [],
                "top_payers": [],
                "top_medications": [],
                "commonly_denied_types": [],
                "commonly_denied_medications": [],
            }

        total_requests = len(events)
        approved_count = sum(1 for e in events if e["decision"] == "approved")
        denied_count = sum(1 for e in events if e["decision"] == "denied")
        pended_count = sum(1 for e in events if e["decision"] == "pended")
        escalated_count = sum(1 for e in events if e.get("escalated", False))
        manual_review_count = sum(1 for e in events if e.get("requires_manual_review", False))
        escalation_approvals = sum(
            1 for e in events if e.get("escalated") and e.get("escalation_outcome") == "approved"
        )
        kpis = {
            "total_requests": total_requests,
            "approval_rate": round((approved_count / total_requests * 100), 1) if total_requests else 0,
            "denial_rate": round((denied_count / total_requests * 100), 1) if total_requests else 0,
            "pended_rate": round((pended_count / total_requests * 100), 1) if total_requests else 0,
            "escalation_rate": round((escalated_count / total_requests * 100), 1) if total_requests else 0,
            "win_back_rate": round((escalation_approvals / escalated_count * 100), 1) if escalated_count else 0,
            "manual_review_rate": round((manual_review_count / total_requests * 100), 1) if total_requests else 0,
        }

        trends_dict: dict[str, dict[str, int]] = {}
        for event in events:
            submitted_date = event["submitted_at"].split("T")[0]
            trends_dict.setdefault(submitted_date, {"approved": 0, "denied": 0, "pended": 0})
            trends_dict[submitted_date][event["decision"]] += 1
        trends = [{"date": d, **counts} for d, counts in sorted(trends_dict.items())]

        denial_reasons: dict[str, dict[str, Any]] = {}
        for event in events:
            if event["decision"] == "denied" and event.get("denial_reason"):
                reason = event["denial_reason"]
                denial_reasons.setdefault(reason, {"count": 0, "times": []})
                denial_reasons[reason]["count"] += 1
                submitted = datetime.fromisoformat(event["submitted_at"])
                decided = datetime.fromisoformat(event["decision_at"])
                denial_reasons[reason]["times"].append((decided - submitted).total_seconds() / 3600)
        denial_insights = [
            {
                "denial_reason": reason,
                "count": data["count"],
                "percent": round((data["count"] / denied_count * 100), 1) if denied_count else 0,
                "median_hours": round(sorted(data["times"])[len(data["times"]) // 2], 1) if data["times"] else 0,
            }
            for reason, data in sorted(denial_reasons.items(), key=lambda x: x[1]["count"], reverse=True)
        ]

        escalation_paths_dict: dict[str, dict[str, Any]] = {}
        for event in events:
            if event.get("escalated") and event.get("escalation_level"):
                level = event["escalation_level"]
                escalation_paths_dict.setdefault(level, {"count": 0, "approved": 0, "times": []})
                escalation_paths_dict[level]["count"] += 1
                if event.get("escalation_outcome") == "approved":
                    escalation_paths_dict[level]["approved"] += 1
                submitted = datetime.fromisoformat(event["submitted_at"])
                decided = datetime.fromisoformat(event["decision_at"])
                escalation_paths_dict[level]["times"].append((decided - submitted).total_seconds() / 3600)
        escalation_paths = [
            {
                "escalation_level": level,
                "count": data["count"],
                "percent": round((data["count"] / escalated_count * 100), 1) if escalated_count else 0,
                "approval_after_escalation_rate": round((data["approved"] / data["count"] * 100), 1)
                if data["count"]
                else 0,
                "median_hours": round(sorted(data["times"])[len(data["times"]) // 2], 1) if data["times"] else 0,
            }
            for level, data in sorted(escalation_paths_dict.items(), key=lambda x: x[1]["count"], reverse=True)
        ]

        denied_events_with_cost = [e for e in events if e["decision"] == "denied" and e.get("estimated_cost")]
        outliers = sorted(
            [
                {
                    "request_id": e["request_id"],
                    "medication_or_service": e["medication_or_service"],
                    "estimated_cost": e["estimated_cost"],
                    "denial_reason": e.get("denial_reason", "N/A"),
                    "payer": e["payer"],
                }
                for e in denied_events_with_cost
            ],
            key=lambda x: x["estimated_cost"],
            reverse=True,
        )[:10]

        payer_counts: dict[str, int] = {}
        med_counts: dict[str, int] = {}
        denied_by_type: dict[str, int] = {}
        denied_by_med: dict[str, int] = {}
        for event in events:
            payer_counts[event["payer"]] = payer_counts.get(event["payer"], 0) + 1
            med_counts[event["medication_or_service"]] = med_counts.get(event["medication_or_service"], 0) + 1
            if event["decision"] == "denied":
                denied_by_type[event["request_type"]] = denied_by_type.get(event["request_type"], 0) + 1
                denied_by_med[event["medication_or_service"]] = denied_by_med.get(event["medication_or_service"], 0) + 1

        top_payers = [{"payer": p, "count": c} for p, c in sorted(payer_counts.items(), key=lambda x: x[1], reverse=True)[:5]]
        top_medications = [
            {"medication_or_service": m, "count": c} for m, c in sorted(med_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        ]
        commonly_denied_types = [
            {"request_type": t, "count": c} for t, c in sorted(denied_by_type.items(), key=lambda x: x[1], reverse=True)
        ]
        commonly_denied_medications = [
            {"medication_or_service": m, "count": c}
            for m, c in sorted(denied_by_med.items(), key=lambda x: x[1], reverse=True)[:10]
        ]
        return {
            "kpis": kpis,
            "trends": trends,
            "denial_insights": denial_insights,
            "escalation_paths": escalation_paths,
            "outliers": outliers,
            "top_payers": top_payers,
            "top_medications": top_medications,
            "commonly_denied_types": commonly_denied_types,
            "commonly_denied_medications": commonly_denied_medications,
        }

    def filter_events(
        self,
        *,
        events: list[dict[str, Any]],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        payers: Optional[list[str]] = None,
        request_types: Optional[list[str]] = None,
        medication_filter: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        filtered = events
        if start_date:
            filtered = [e for e in filtered if e["submitted_at"] >= start_date]
        if end_date:
            end_dt = datetime.fromisoformat(end_date) + timedelta(days=1)
            filtered = [e for e in filtered if e["submitted_at"] < end_dt.isoformat()]
        if payers:
            filtered = [e for e in filtered if e["payer"] in payers]
        if request_types:
            filtered = [e for e in filtered if e["request_type"] in request_types]
        if medication_filter:
            q = medication_filter.lower()
            filtered = [e for e in filtered if q in e["medication_or_service"].lower()]
        return filtered

    def load_real_data_from_patient_table(self, patient_table: dict[str, Any]) -> list[dict[str, Any]]:
        if not patient_table or "columns" not in patient_table or "rows" not in patient_table:
            return []
        columns = patient_table["columns"]
        rows = patient_table["rows"]
        col_map = {col: idx for idx, col in enumerate(columns)}
        events: list[dict[str, Any]] = []
        for row in rows:
            try:
                events.append(
                    {
                        "request_id": row[col_map.get("auth_id", 0)] if "auth_id" in col_map else f"AUTH{len(events)}",
                        "patient_id": row[col_map.get("patient_id", 0)] if "patient_id" in col_map else "UNKNOWN",
                        "payer": row[col_map.get("insurance_provider", 0)] if "insurance_provider" in col_map else "Unknown Payer",
                        "request_type": self._infer_request_type(row, col_map),
                        "medication_or_service": row[col_map.get("procedure_description", 0)]
                        if "procedure_description" in col_map
                        else "Unknown Service",
                        "submitted_at": self._parse_date(row[col_map.get("request_date", 0)])
                        if "request_date" in col_map
                        else datetime.now().isoformat(),
                        "decision_at": self._parse_date(row[col_map.get("approval_date", 0)])
                        if "approval_date" in col_map
                        else datetime.now().isoformat(),
                        "decision": self._map_status(row[col_map.get("status", 0)]) if "status" in col_map else "approved",
                        "denial_reason": row[col_map.get("insurance_response", 0)]
                        if "insurance_response" in col_map and "denied" in str(row[col_map.get("status", 0)]).lower()
                        else None,
                        "escalated": False,
                        "escalation_level": None,
                        "escalation_outcome": None,
                        "requires_manual_review": "manual" in str(row[col_map.get("notes", 0)]).lower()
                        if "notes" in col_map
                        else False,
                        "estimated_cost": float(row[col_map.get("estimated_cost", 0)])
                        if "estimated_cost" in col_map and row[col_map.get("estimated_cost", 0)]
                        else 0,
                        "units_requested": int(row[col_map.get("units_approved", 0)])
                        if "units_approved" in col_map and row[col_map.get("units_approved", 0)]
                        else 1,
                        "units_approved": int(row[col_map.get("units_approved", 0)])
                        if "units_approved" in col_map and row[col_map.get("units_approved", 0)]
                        else None,
                    }
                )
            except Exception:
                continue
        return events

    def _infer_request_type(self, row: list[Any], col_map: dict[str, int]) -> str:
        if "procedure_code" in col_map:
            code = str(row[col_map["procedure_code"]])
            if code.startswith("J"):
                return "drug"
            if code.startswith("CPT"):
                return "procedure"
        if "procedure_description" in col_map:
            desc = str(row[col_map["procedure_description"]]).lower()
            if any(word in desc for word in ["injection", "medication", "drug"]):
                return "drug"
            if any(word in desc for word in ["mri", "ct", "scan", "imaging"]):
                return "imaging"
        return "procedure"

    def _map_status(self, status: Any) -> str:
        status_str = str(status).lower()
        if "approved" in status_str or "authorize" in status_str:
            return "approved"
        if "denied" in status_str or "reject" in status_str:
            return "denied"
        if "pend" in status_str or "review" in status_str:
            return "pended"
        return "approved"

    def _parse_date(self, date_val: Any) -> str:
        if not date_val:
            return datetime.now().isoformat()
        try:
            if isinstance(date_val, str):
                for fmt in ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y"]:
                    try:
                        return datetime.strptime(date_val, fmt).isoformat()
                    except ValueError:
                        continue
            return str(date_val)
        except Exception:
            return datetime.now().isoformat()
