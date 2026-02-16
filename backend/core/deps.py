from __future__ import annotations

from functools import lru_cache

from fastapi import Request

from backend.db.client import DatabricksSqlClient
from backend.settings import get_settings


@lru_cache(maxsize=1)
def _db_client() -> DatabricksSqlClient:
    return DatabricksSqlClient(get_settings())


def get_db_client() -> DatabricksSqlClient:
    return _db_client()


def get_request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)
