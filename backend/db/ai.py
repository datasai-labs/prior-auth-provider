from __future__ import annotations

import json
import logging
import time
from io import BytesIO
from typing import Any

import requests
from databricks.sdk import WorkspaceClient

from backend.db.client import DatabricksNotConfigured
from backend.settings import Settings

logger = logging.getLogger(__name__)


def _extract_bearer_token(ws: WorkspaceClient) -> str:
    headers = ws.config.authenticate()
    auth_header = headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise DatabricksNotConfigured("Unable to resolve Bearer token from Databricks SDK auth context.")
    return auth_header[7:]


class DatabricksAIClient:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._workspace = WorkspaceClient()
        self._host = (self._workspace.config.host or settings.workspace_base_url or "").rstrip("/")
        self._warehouse_id = settings.sql_warehouse_id
        if not self._host or not self._warehouse_id:
            raise DatabricksNotConfigured("Databricks host or SQL warehouse id is not configured.")

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {_extract_bearer_token(self._workspace)}",
            "Content-Type": "application/json",
        }

    def ai_parse_document(self, pdf_base64: str) -> dict[str, Any]:
        sql_endpoint = f"{self._host}/api/2.0/sql/statements"
        payload: dict[str, Any] = {
            "warehouse_id": self._warehouse_id,
            "statement": "SELECT ai_parse_document(unbase64(:pdf)) AS parsed",
            "parameters": [{"name": "pdf", "value": pdf_base64}],
            "wait_timeout": "30s",
        }
        resp = requests.post(sql_endpoint, headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        body = resp.json()

        state = (body.get("status") or {}).get("state")
        if state == "SUCCEEDED" and body.get("result"):
            cell = body["result"]["data_array"][0][0]
            return json.loads(cell) if isinstance(cell, str) else cell

        statement_id = body.get("statement_id") or body.get("id")
        if not statement_id:
            raise RuntimeError("No statement id returned from SQL statements API.")

        get_url = f"{sql_endpoint}/{statement_id}"
        for _ in range(30):
            poll = requests.get(get_url, headers=self._headers(), timeout=10)
            poll.raise_for_status()
            polled = poll.json()
            poll_state = (polled.get("status") or {}).get("state") or polled.get("status")
            if poll_state == "SUCCEEDED" and polled.get("result"):
                cell = polled["result"]["data_array"][0][0]
                return json.loads(cell) if isinstance(cell, str) else cell
            if poll_state in ("FAILED", "CANCELED"):
                raise RuntimeError(f"SQL statement {poll_state}: {polled}")
            time.sleep(1)
        raise TimeoutError("Timed out waiting for OCR statement result.")

    def fm_claude(self, messages: list[dict[str, Any]]) -> str:
        endpoint = self._settings.claude_endpoint_name
        url = f"{self._host}/serving-endpoints/{endpoint}/invocations"
        payload = {"messages": messages, "max_tokens": 4096}
        resp = requests.post(url, headers=self._headers(), json=payload, timeout=60)
        resp.raise_for_status()
        body = resp.json()
        return body["choices"][0]["message"]["content"]

    def upload_to_volume(self, volume_file_path: str, content: bytes) -> None:
        self._workspace.files.upload(volume_file_path, BytesIO(content), overwrite=True)

    def download_from_volume(self, volume_file_path: str) -> bytes:
        try:
            downloaded = self._workspace.files.download(volume_file_path)
            return downloaded.contents.read()
        except Exception:
            # Fall back to REST path when SDK download is unavailable.
            pass

        endpoint = f"{self._host}/api/2.0/files/download"
        resp = requests.get(
            endpoint,
            headers={"Authorization": f"Bearer {_extract_bearer_token(self._workspace)}"},
            params={"path": volume_file_path},
            timeout=60,
        )
        if resp.status_code == 404:
            raise FileNotFoundError(volume_file_path)
        resp.raise_for_status()
        return resp.content
