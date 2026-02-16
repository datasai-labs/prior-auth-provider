from __future__ import annotations

from backend.settings import get_settings


def fq(table: str) -> str:
    settings = get_settings()
    return f"{settings.databricks_catalog}.{settings.databricks_schema}.{table}"


class QueryBuilder:
    def __init__(self, table: str):
        self._table = table
        self._where: list[str] = []
        self._params: dict[str, object] = {}

    def eq(self, column: str, value: object, key: str) -> "QueryBuilder":
        if value is None or value == "":
            return self
        self._where.append(f"{column} = :{key}")
        self._params[key] = value
        return self

    def like(self, column: str, value: object, key: str) -> "QueryBuilder":
        if value is None or value == "":
            return self
        self._where.append(f"lower({column}) LIKE :{key}")
        self._params[key] = f"%{str(value).lower()}%"
        return self

    def where_sql(self) -> tuple[str, dict[str, object]]:
        if not self._where:
            return "", self._params
        return f" WHERE {' AND '.join(self._where)}", self._params
