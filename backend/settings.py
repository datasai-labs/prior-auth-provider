from __future__ import annotations

from functools import lru_cache
from typing import Optional
from urllib.parse import urlparse

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "dev"
    log_level: str = "INFO"
    cors_allow_origins: str = "*"

    databricks_server_hostname: Optional[str] = None
    databricks_host: Optional[str] = None
    databricks_workspace_url: Optional[str] = None
    databricks_http_path: Optional[str] = None
    databricks_sql_warehouse_http_path: Optional[str] = None
    databricks_token: Optional[str] = None
    databricks_access_token: Optional[str] = None
    databricks_client_id: Optional[str] = None
    databricks_client_secret: Optional[str] = None
    databricks_account_id: Optional[str] = None
    warehouse_id: Optional[str] = None

    databricks_catalog: str = "main"
    databricks_schema: str = "prior_auth_demo"

    genie_space_id: Optional[str] = None
    genie_space_title: Optional[str] = None
    genie_space_base_url: Optional[str] = None
    uc_volume_path: Optional[str] = None
    claude_endpoint_name: str = "databricks-claude-3-7-sonnet"

    kpi_cache_ttl_seconds: int = 60

    @property
    def server_hostname(self) -> Optional[str]:
        if self.databricks_server_hostname:
            return self.databricks_server_hostname
        raw = self.databricks_host or self.databricks_workspace_url
        if not raw:
            return None
        if "://" in raw:
            return urlparse(raw).netloc or None
        return raw

    @property
    def workspace_base_url(self) -> Optional[str]:
        raw = self.databricks_host or self.databricks_workspace_url
        if raw:
            if raw.startswith("http://") or raw.startswith("https://"):
                return raw.rstrip("/")
            return f"https://{raw.rstrip('/')}"
        if self.server_hostname:
            return f"https://{self.server_hostname}"
        return None

    @property
    def http_path(self) -> Optional[str]:
        raw = self.databricks_http_path or self.databricks_sql_warehouse_http_path
        if not raw:
            return None
        if raw.startswith("/"):
            return raw
        return f"/sql/1.0/warehouses/{raw}"

    @property
    def sql_warehouse_id(self) -> Optional[str]:
        if self.warehouse_id:
            return self.warehouse_id
        path = self.http_path
        if not path:
            return None
        parts = path.strip("/").split("/")
        if "warehouses" in parts:
            idx = parts.index("warehouses")
            if len(parts) > idx + 1:
                return parts[idx + 1]
        return None

    @property
    def token(self) -> Optional[str]:
        return self.databricks_token or self.databricks_access_token

    @property
    def configured(self) -> bool:
        return bool(self.server_hostname and self.http_path)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
