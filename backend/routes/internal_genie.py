from __future__ import annotations

import logging
from json import loads
from datetime import timedelta
from typing import Any
from urllib.request import Request, urlopen

from databricks.sdk import WorkspaceClient

from backend.settings import Settings

logger = logging.getLogger(__name__)


class GenieService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._workspace = WorkspaceClient()
        self._host = (self._workspace.config.host or "").rstrip("/")
        self._token = self._workspace.config.token or self._extract_token_from_auth_context()
        if not self._host or not self._token:
            raise RuntimeError("Unable to resolve Databricks host/token from WorkspaceClient")
        if not settings.sql_warehouse_id:
            raise RuntimeError("SQL warehouse id is not configured")
        self.space_id = settings.genie_space_id or self._resolve_space_id_from_title(settings.genie_space_title)
        if not self.space_id:
            raise RuntimeError("Configure GENIE_SPACE_ID or GENIE_SPACE_TITLE")
        self.warehouse_id = settings.sql_warehouse_id

    def _extract_token_from_auth_context(self) -> str | None:
        try:
            headers = self._workspace.config.authenticate()
        except Exception:  # noqa: BLE001
            return None
        auth_header = headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:]
        return None

    def _resolve_space_id_from_title(self, title: str | None) -> str | None:
        if not title:
            return None
        req = Request(
            url=f"{self._host}/api/2.0/genie/spaces",
            headers={"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"},
            method="GET",
        )
        with urlopen(req) as resp:
            payload = loads(resp.read().decode("utf-8"))
        matches = [item for item in payload.get("spaces", []) if item.get("title") == title and item.get("space_id")]
        if not matches:
            return None
        for timestamp_key in ("updated_at", "created_at"):
            if all(timestamp_key in item for item in matches):
                matches.sort(key=lambda item: item.get(timestamp_key) or 0, reverse=True)
                break
        return matches[0].get("space_id")

    def _execute_sql(self, sql_text: str) -> tuple[list[str], list[list[Any]]]:
        response = self._workspace.statement_execution.execute_statement(
            warehouse_id=self.warehouse_id,
            statement=sql_text,
            wait_timeout="50s",
        )
        state_str = str(response.status.state)
        if "SUCCEEDED" not in state_str and response.status.state != "SUCCEEDED":
            logger.warning("SQL statement failed with state: %s", response.status.state)
            return [], []

        result = response.result
        if not result:
            return [], []
        manifest = response.manifest
        if not manifest or not manifest.schema:
            return [], []

        columns = [c.name for c in manifest.schema.columns]
        if hasattr(result, "data_array") and result.data_array:
            return columns, result.data_array
        return columns, []

    def get_patient(self, patient_id: str) -> dict[str, Any]:
        prompt = (
            f"Write and RUN SQL to fetch all patient, prior authorization, and medical history records for patient_id='{patient_id}'. "
            "Use bronze_patients as p, bronze_prior_auth_requests as pa, and bronze_medical_history as mh. "
            "Join p and pa on patient_id, and left join mh on patient_id. "
            "Return a FLAT TABLE with one row per prior-auth/medical-history combination and include all columns from p and pa. "
            "For medical history fields, alias them with an 'mh_' prefix (for example mh_record_date, mh_icd10_code, mh_condition_desc)."
        )
        response = self._workspace.genie.start_conversation_and_wait(
            space_id=self.space_id,
            content=prompt,
            timeout=timedelta(minutes=2),
        )
        sql_text: str | None = None
        attachments = response.attachments or []
        for att in attachments:
            if hasattr(att, "query") and att.query:
                sql_text = getattr(att.query, "query", None) or getattr(att.query, "sql", None)
                if sql_text:
                    break

        if not sql_text:
            return {
                "genie_text": response.content,
                "sql": None,
                "columns": [],
                "rows": [],
                "error": "Genie did not generate SQL",
            }

        columns, rows = self._execute_sql(sql_text)
        return {
            "columns": columns,
            "rows": rows,
            "genie_text": response.content,
            "sql": sql_text,
        }
