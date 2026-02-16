from __future__ import annotations

import json
import logging
from typing import Any

from backend.db.ai import DatabricksAIClient
from backend.routes.internal_form_intelligence import infer_field_metadata, validate_fields
from backend.settings import Settings

logger = logging.getLogger(__name__)


class LlmService:
    def __init__(self, settings: Settings) -> None:
        self._ai = DatabricksAIClient(settings)

    def _build_patient_context(self, patient: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(patient, dict):
            return {}
        columns = patient.get("columns")
        rows = patient.get("rows")
        if not columns or not rows:
            return patient
        records: list[dict[str, Any]] = []
        for row in rows:
            rec: dict[str, Any] = {}
            for i, col in enumerate(columns):
                if i < len(row):
                    rec[col] = row[i]
            records.append(rec)
        patient_info: dict[str, Any] = {}
        prior_auths: list[dict[str, Any]] = []
        patient_fields = {
            "patient_id",
            "first_name",
            "last_name",
            "date_of_birth",
            "gender",
            "insurance_provider",
            "insurance_id",
            "primary_diagnosis",
            "treating_physician",
            "contact_phone",
            "contact_email",
            "address_street",
            "address_city",
            "address_state",
            "address_zip",
        }
        auth_fields = {
            "auth_id",
            "request_date",
            "approval_date",
            "status",
            "procedure_code",
            "procedure_description",
            "diagnosis_code",
            "requesting_provider",
            "insurance_response",
            "notes",
            "estimated_cost",
            "units_approved",
        }
        medical_fields = {
            "mh_medical_record_id",
            "mh_record_date",
            "mh_icd10_code",
            "mh_condition_desc",
            "mh_condition_status",
            "mh_severity",
            "mh_source",
            "mh_notes",
        }
        for record in records:
            if not patient_info:
                for field in patient_fields:
                    if field in record:
                        patient_info[field] = record[field]
            auth_record = {f: record[f] for f in auth_fields if f in record}
            auth_record.update({f: record[f] for f in medical_fields if f in record})
            if auth_record:
                prior_auths.append(auth_record)

        medical_history: list[dict[str, Any]] = []
        seen_medical_ids: set[Any] = set()
        for record in records:
            item = {f: record[f] for f in medical_fields if f in record}
            if not item:
                continue
            record_id = item.get("mh_medical_record_id")
            dedupe_key = record_id or (
                item.get("mh_record_date"),
                item.get("mh_icd10_code"),
                item.get("mh_condition_desc"),
            )
            if dedupe_key in seen_medical_ids:
                continue
            seen_medical_ids.add(dedupe_key)
            medical_history.append(item)
        return {
            "patient": patient_info,
            "prior_authorizations": prior_auths,
            "medical_history": medical_history,
            "record_count": len(records),
            "sql_query": patient.get("sql"),
        }

    def resolve_fields(self, ocr: dict[str, Any], patient: dict[str, Any]) -> dict[str, Any]:
        pdf_fields: list[str] = []
        ocr_content: dict[str, Any] = ocr
        if isinstance(ocr, dict) and "pdf_fields" in ocr:
            pdf_fields = list((ocr.get("pdf_fields") or {}).keys())
            ocr_content = ocr.get("ocr_content", {})

        metadata = infer_field_metadata(ocr_content)
        patient_context = self._build_patient_context(patient)

        if pdf_fields and len(pdf_fields) > 5:
            system = (
                "You map patient data into exact PDF field identifiers. "
                "Return JSON only with shape {\"fields\": {<pdf_field_name>: {\"value\": ..., \"confidence\": ..., "
                "\"needs_review\": false, \"display_name\": \"...\"}}}. "
                "Use only keys listed in pdf_field_names."
            )
        else:
            system = (
                "You fill prior-authorization fields based on OCR labels and patient data. "
                "Return JSON only with shape {\"fields\": {<label>: {\"value\": ..., \"confidence\": ..., \"needs_review\": ...}}}."
            )

        user_payload = {
            "pdf_field_names": pdf_fields,
            "ocr_text_content": ocr_content,
            "field_type_hints": metadata,
            "patient_data": patient_context,
        }
        content = self._ai.fm_claude(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(user_payload, indent=2)},
            ]
        )
        text = content.strip()
        if "```" in text:
            parts = text.split("```")
            for part in parts:
                p = part.strip()
                if p.startswith("json"):
                    p = p[4:].strip()
                if p.startswith("{"):
                    text = p
                    break
        try:
            result = json.loads(text)
            if not isinstance(result, dict):
                result = {"fields": {}}
        except Exception:
            result = {"fields": {}, "raw": text[:4000], "parse_error": "LLM response was not valid JSON"}

        if "fields" not in result or not isinstance(result["fields"], dict):
            result["fields"] = {}
        result["fields"] = validate_fields(result["fields"], metadata)
        return result
