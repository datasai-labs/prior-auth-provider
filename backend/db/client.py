from __future__ import annotations

from decimal import Decimal
import logging
import time
from dataclasses import dataclass
from typing import Any, Optional

from databricks import sql

from backend.settings import Settings

logger = logging.getLogger(__name__)


class DatabricksNotConfigured(RuntimeError):
    pass


class DatabricksPermissionError(RuntimeError):
    pass


@dataclass(frozen=True)
class QueryResult:
    rows: list[dict[str, Any]]


def _looks_like_permission_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "insufficient privileges" in msg or "sqlstate: 42501" in msg or "insufficient_permissions" in msg


def _normalize_cell(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    return value


class DatabricksSqlClient:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._auth_method: Optional[str] = None
        self._sdk_auth_checked = False
        self._sdk_auth: Optional[tuple[str, str]] = None
        self._sdk_config: Any = None

    def _get_sdk_credentials(self) -> Optional[tuple[str, str]]:
        if self._sdk_auth_checked:
            return self._sdk_auth

        self._sdk_auth_checked = True
        try:
            from databricks.sdk import WorkspaceClient

            client = WorkspaceClient()
            cfg = client.config
            self._sdk_config = cfg
            host = cfg.host
            if not host:
                return None
            if "://" in host:
                host = host.split("://", 1)[1].rstrip("/")

            token = cfg.token
            if not token:
                headers = cfg.authenticate()
                auth_header = headers.get("Authorization", "")
                if auth_header.startswith("Bearer "):
                    token = auth_header[7:]

            if not token:
                return None

            self._sdk_auth = (host, token)
            logger.info("Using Databricks SDK ambient service principal auth")
            return self._sdk_auth
        except Exception as exc:  # noqa: BLE001
            logger.debug("SDK credentials unavailable: %s", exc)
            return None

    def _resolve_auth(self) -> tuple[str, str, str]:
        http_path = self._settings.http_path
        if not http_path:
            raise DatabricksNotConfigured(
                "DATABRICKS_HTTP_PATH or DATABRICKS_SQL_WAREHOUSE_HTTP_PATH is not set."
            )

        sdk_creds = self._get_sdk_credentials()
        if sdk_creds:
            hostname, token = sdk_creds
            self._auth_method = "ambient_sp"
            return hostname, http_path, token

        if self._settings.token and self._settings.server_hostname:
            self._auth_method = "explicit_token"
            return self._settings.server_hostname, http_path, self._settings.token

        raise DatabricksNotConfigured(
            "No Databricks auth available. On Databricks Apps use ambient service principal, "
            "or set DATABRICKS_TOKEN and DATABRICKS_SERVER_HOSTNAME for local development."
        )

    def query(self, sql_text: str, params: Optional[dict[str, Any]] = None) -> QueryResult:
        params = params or {}
        hostname, http_path, token = self._resolve_auth()
        last_error: Optional[Exception] = None

        for attempt in range(3):
            try:
                with sql.connect(
                    server_hostname=hostname,
                    http_path=http_path,
                    access_token=token,
                ) as conn:
                    with conn.cursor() as cur:
                        cur.execute(sql_text, params)
                        cols = [d[0] for d in cur.description] if cur.description else []
                        data = cur.fetchall()
                rows: list[dict[str, Any]] = []
                for row in data:
                    normalized = [_normalize_cell(value) for value in row]
                    rows.append(dict(zip(cols, normalized)))
                return QueryResult(rows=rows)
            except Exception as exc:  # noqa: BLE001
                if _looks_like_permission_error(exc):
                    raise DatabricksPermissionError(str(exc)) from exc
                last_error = exc
                transient = any(
                    t in str(exc).lower() for t in ["timeout", "throttl", "temporarily unavailable", "connection"]
                )
                if attempt == 2 or not transient:
                    raise
                time.sleep(0.4 * (2**attempt))

        if last_error:
            raise last_error
        return QueryResult(rows=[])

    def fetch_all(self, sql_text: str, params: Optional[dict[str, Any]] = None) -> QueryResult:
        return self.query(sql_text, params)

    def fetch_scalar(self, sql_text: str, params: Optional[dict[str, Any]] = None) -> Any:
        rows = self.fetch_all(sql_text, params).rows
        if not rows:
            return None
        first = rows[0]
        return next(iter(first.values())) if first else None

    def fetch_paged(self, data_sql: str, count_sql: str, params: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
        items = self.fetch_all(data_sql, params).rows
        total = int(self.fetch_scalar(count_sql, params) or 0)
        return items, total
