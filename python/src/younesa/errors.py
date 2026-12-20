"""Exceptions raised by the Younesa client.

Every exception carries the HTTP status, the API's ``reason_code`` and its
``error`` message, plus the parsed response body when there is one.
"""

from typing import Any, Dict, Optional


class YounesaError(Exception):
    """Base class for every error the client raises."""

    def __init__(
        self,
        message: str,
        status: Optional[int] = None,
        reason_code: Optional[str] = None,
        body: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.reason_code = reason_code
        self.body = body or {}
        self.headers = dict(headers or {})

    def __str__(self) -> str:
        parts = []
        if self.status is not None:
            parts.append(str(self.status))
        if self.reason_code:
            parts.append(self.reason_code)
        prefix = " ".join(parts)
        return f"{prefix}: {self.message}" if prefix else self.message


class BadRequestError(YounesaError):
    """400: a parameter is wrong. The message names the problem."""


class AuthenticationError(YounesaError):
    """401: the API key is missing, mistyped or revoked."""


class QuotaExceededError(YounesaError):
    """402: the plan's allowance is used up."""


class PermissionDeniedError(YounesaError):
    """403: the plan does not include this surface or route."""


class NotFoundError(YounesaError):
    """404: no company or resource matches what was sent."""


class ConflictError(YounesaError):
    """409: conflict while reading a snapshot or resource."""


class RateLimitError(YounesaError):
    """429: too many requests, or too many at once.

    ``retry_after`` is the ``Retry-After`` header in seconds, when sent.
    """

    @property
    def retry_after(self) -> Optional[float]:
        return parse_retry_after(self.headers.get("Retry-After") or self.headers.get("retry-after"))


class ServerError(YounesaError):
    """5xx: the service could not answer. Safe to retry later."""


STATUS_ERRORS = {
    400: BadRequestError,
    401: AuthenticationError,
    402: QuotaExceededError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    429: RateLimitError,
}


def error_for_status(status: int):
    if status in STATUS_ERRORS:
        return STATUS_ERRORS[status]
    if status >= 500:
        return ServerError
    return YounesaError


def parse_retry_after(value: Optional[str]) -> Optional[float]:
    if value is None:
        return None
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return None
    return max(seconds, 0.0)
