from __future__ import annotations

import re
from typing import Any

DATE_HINTS = {"date", "dob", "service_date"}
CODE_HINTS = {"icd", "cpt", "diagnosis", "dx"}
BOOL_HINTS = {"checkbox", "yes", "no", "consent", "agree"}
PHONE_HINTS = {"phone"}
ZIP_HINTS = {"zip"}
STATE_HINTS = {"state"}

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ICD_RE = re.compile(r"^[A-TV-Z][0-9][A-Z0-9](?:\.[A-Z0-9]{1,4})?$")
_CPT_RE = re.compile(r"^\d{5}$")
_PHONE_RE = re.compile(r"^[\d\-\+\(\)\s]{7,}$")
_ZIP_RE = re.compile(r"^\d{5}(?:-\d{4})?$")
_STATE_RE = re.compile(r"^[A-Z]{2}$")


def _normalize_confidence(value: Any, valid: bool) -> float:
    if value is None:
        return 0.9 if valid else 0.5
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        labels = {"high": 0.95, "medium": 0.7, "med": 0.7, "low": 0.35}
        if normalized in labels:
            return labels[normalized]
        if normalized.endswith("%"):
            try:
                return float(normalized[:-1]) / 100.0
            except ValueError:
                return 0.5
        try:
            return float(normalized)
        except ValueError:
            return 0.5
    return 0.5


def infer_field_metadata(ocr: dict[str, Any]) -> dict[str, dict[str, Any]]:
    fields: dict[str, dict[str, Any]] = {}
    items: list[tuple[Any, Any]] = []
    if isinstance(ocr, dict) and "fields" in ocr and isinstance(ocr["fields"], dict):
        items = list(ocr["fields"].items())
    elif isinstance(ocr, dict):
        items = list(ocr.items())

    for name, _value in items:
        lname = str(name).lower()
        ftype = "text"
        if any(h in lname for h in DATE_HINTS):
            ftype = "date"
        elif any(h in lname for h in CODE_HINTS):
            ftype = "code"
        elif any(h in lname for h in BOOL_HINTS):
            ftype = "checkbox"
        elif any(h in lname for h in PHONE_HINTS):
            ftype = "phone"
        elif any(h in lname for h in ZIP_HINTS):
            ftype = "zip"
        elif any(h in lname for h in STATE_HINTS):
            ftype = "state"
        fields[str(name)] = {"type": ftype}
    return fields


def _validate_value(ftype: str, value: Any) -> bool:
    if value is None:
        return False
    s = str(value).strip()
    if ftype == "date":
        return bool(_DATE_RE.match(s))
    if ftype == "code":
        return bool(_ICD_RE.match(s) or _CPT_RE.match(s))
    if ftype == "checkbox":
        return isinstance(value, (bool, str))
    if ftype == "phone":
        return bool(_PHONE_RE.match(s))
    if ftype == "zip":
        return bool(_ZIP_RE.match(s))
    if ftype == "state":
        return bool(_STATE_RE.match(s))
    return True


def validate_fields(fields: dict[str, Any], metadata: dict[str, dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, entry in fields.items():
        ftype = metadata.get(name, {}).get("type", "text")
        value = entry.get("value") if isinstance(entry, dict) else entry
        valid = _validate_value(ftype, value)
        confidence = entry.get("confidence") if isinstance(entry, dict) else None
        confidence = _normalize_confidence(confidence, valid)
        needs_review = entry.get("needs_review") if isinstance(entry, dict) else None
        if needs_review is None:
            needs_review = not valid
        reason = entry.get("reason") if isinstance(entry, dict) else None
        if not valid and not reason:
            reason = f"{ftype} validation failed"
        out[name] = {
            "value": value,
            "confidence": confidence,
            "needs_review": bool(needs_review),
            "reason": reason,
            "type": ftype,
        }
    return out
