from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import wraps
from io import BytesIO
from typing import Any, Callable, Optional, TypeVar

from PyPDF2 import PdfReader

logger = logging.getLogger(__name__)
F = TypeVar("F", bound=Callable[..., Any])


def retry_on_error(
    *,
    max_attempts: int = 3,
    base_sleep_seconds: float = 0.5,
    retry_if: Optional[Callable[[Exception], bool]] = None,
) -> Callable[[F], F]:
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_error: Optional[Exception] = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:  # noqa: BLE001
                    last_error = exc
                    should_retry = retry_if(exc) if retry_if else True
                    if not should_retry or attempt == max_attempts - 1:
                        raise
                    sleep_for = base_sleep_seconds * (2**attempt)
                    logger.warning("Retrying %s after error: %s", func.__name__, exc)
                    time.sleep(sleep_for)
            if last_error:
                raise last_error

        return wrapper  # type: ignore[return-value]

    return decorator


class CircuitBreakerOpenError(RuntimeError):
    pass


@dataclass
class CircuitBreaker:
    name: str
    failure_threshold: int = 5
    recovery_timeout_seconds: int = 60
    expected_exception: type[Exception] = Exception
    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    state: str = "closed"

    def _should_half_open(self) -> bool:
        if not self.last_failure_time:
            return True
        return datetime.now() >= self.last_failure_time + timedelta(seconds=self.recovery_timeout_seconds)

    def _on_success(self) -> None:
        self.failure_count = 0
        self.state = "closed"

    def _on_failure(self) -> None:
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            logger.error("Circuit breaker '%s' opened", self.name)

    def call(self, func: Callable[..., Any], *args, **kwargs) -> Any:
        if self.state == "open":
            if self._should_half_open():
                self.state = "half_open"
            else:
                raise CircuitBreakerOpenError(f"Circuit breaker '{self.name}' is open")
        try:
            value = func(*args, **kwargs)
            self._on_success()
            return value
        except self.expected_exception:
            self._on_failure()
            raise


_breakers: dict[str, CircuitBreaker] = {}


def circuit_breaker(name: str, *, failure_threshold: int = 5, recovery_timeout_seconds: int = 60) -> Callable[[F], F]:
    breaker = _breakers.setdefault(
        name,
        CircuitBreaker(
            name=name,
            failure_threshold=failure_threshold,
            recovery_timeout_seconds=recovery_timeout_seconds,
        ),
    )

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args, **kwargs):
            return breaker.call(func, *args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator


class PDFValidationError(ValueError):
    pass


def validate_pdf(pdf_bytes: bytes) -> bool:
    if not pdf_bytes or len(pdf_bytes) < 100:
        raise PDFValidationError("PDF file is too small or empty.")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise PDFValidationError("Invalid PDF header.")
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        if len(reader.pages) == 0:
            raise PDFValidationError("PDF has no pages.")
    except PDFValidationError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise PDFValidationError(f"PDF parsing failed: {exc}") from exc
    return True


@dataclass
class FieldValidationResult:
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    low_confidence_fields: list[str] = field(default_factory=list)
    missing_required_fields: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    @property
    def needs_review(self) -> bool:
        return bool(self.warnings or self.low_confidence_fields)


def validate_field_confidence(
    fields: dict[str, Any],
    *,
    confidence_threshold: float = 0.7,
    required_fields: Optional[list[str]] = None,
) -> FieldValidationResult:
    result = FieldValidationResult()
    if required_fields is None:
        required_fields = ["Member Name", "Insurance ID#", "Date of Birth", "Provider Name"]

    for field_name, field_data in fields.items():
        if not isinstance(field_data, dict):
            continue
        confidence = float(field_data.get("confidence", 1.0))
        value = field_data.get("value")
        needs_review = bool(field_data.get("needs_review", False))

        if confidence < confidence_threshold:
            result.low_confidence_fields.append(field_name)
            result.warnings.append(f"Field '{field_name}' has low confidence ({confidence:.2f})")

        if needs_review:
            reason = field_data.get("reason", "Unknown")
            result.warnings.append(f"Field '{field_name}' needs manual review: {reason}")

        if field_name in required_fields and (value is None or value == ""):
            result.missing_required_fields.append(field_name)
            result.warnings.append(f"Required field '{field_name}' is missing or empty and needs manual review")
    return result
