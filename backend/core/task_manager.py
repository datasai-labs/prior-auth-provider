from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass
class TaskInfo:
    status: str = "pending"  # pending|running|success|error
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None


_tasks: dict[str, TaskInfo] = {}


def create_task(coro_factory: Callable[[], Any]) -> str:
    task_id = uuid.uuid4().hex
    info = TaskInfo(status="running")
    _tasks[task_id] = info

    async def _runner() -> None:
        try:
            res = coro_factory()
            if asyncio.iscoroutine(res):
                res = await res
            info.result = res
            info.status = "success"
        except Exception as exc:  # noqa: BLE001
            info.error = str(exc)
            info.status = "error"

    asyncio.create_task(_runner())
    return task_id


def get_status(task_id: str) -> TaskInfo:
    return _tasks.get(task_id, TaskInfo(status="error", error="not_found"))


def update_task_result(task_id: str, patch: dict[str, Any], status: Optional[str] = None) -> None:
    info = _tasks.get(task_id)
    if not info:
        return
    baseline: dict[str, Any] = info.result or {}
    baseline.update(patch)
    info.result = baseline
    if status:
        info.status = status
