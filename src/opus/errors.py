"""Every error the SDK raises. Branch on `code` (or `error_type`), never on the message."""

from __future__ import annotations

import json
import math
import re
import time
from email.utils import parsedate_to_datetime
from typing import Any, Generic, TypeVar

import httpx

DOCS_ERRORS = "https://docs.opus.mn/errors/"

T = TypeVar("T")


class OpusError(Exception):
    """Base of every error the SDK raises."""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        code: str | None = None,
        error_type: str | None = None,
        request_id: str | None = None,
        retryable: bool = False,
        retry_after: float | None = None,
        hint: str | None = None,
        details: dict[str, Any] | None = None,
        doc_url: str | None = None,
        field: str | None = None,
        headers: httpx.Headers | None = None,
        problem: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        """HTTP status, or None when no response arrived."""
        self.code = code
        """Stable machine code such as `outside_window`. Codes added later arrive as plain strings."""
        self.error_type = error_type
        """The class of the error: `invalid_request`, `authentication`, `permission`, `not_found`, ..."""
        self.request_id = request_id
        """The `X-Request-Id` of the response; quote it when asking for support."""
        self.retryable = retryable
        """True when the same request may succeed if repeated later."""
        self.retry_after = retry_after
        """Seconds to wait before repeating, when the API said so."""
        self.hint = hint
        """How to fix the request, for people and AI agents."""
        self.details = details
        """Machine-readable context of the code."""
        self.doc_url = doc_url
        """Documentation page of the code."""
        self.field = field
        """The request field or header at fault, when known."""
        self.headers = headers
        self.problem = problem
        """The full error body, for members this class does not lift (`platform`, `title`, ...)."""


class OpusAPIError(OpusError):
    """The API answered with an error status. The subclasses name the common statuses."""

    status: int


class BadRequestError(OpusAPIError):
    """400"""


class AuthenticationError(OpusAPIError):
    """401"""


class PaymentRequiredError(OpusAPIError):
    """402: the send costs money the prepaid balance or the monthly spend limit does not cover.

    `error_type` is `billing` (`insufficient_balance`, `spend_limit_reached`, `billing_account_required`).
    Never retried: add money, raise the limit or wait for the next month.
    """


class PermissionDeniedError(OpusAPIError):
    """403"""


class NotFoundError(OpusAPIError):
    """404"""


class ConflictError(OpusAPIError):
    """409"""


class UnprocessableEntityError(OpusAPIError):
    """422"""


class RateLimitError(OpusAPIError):
    """429"""


class InternalServerError(OpusAPIError):
    """5xx"""


class OpusConnectionError(OpusError):
    """No response arrived: DNS, TCP, TLS or a reset connection. Retried by default."""


class OpusTimeoutError(OpusConnectionError):
    """No response within the timeout. Retried by default."""


class OpusWaitTimeoutError(OpusError, Generic[T]):
    """A `wait_for` or `send_and_wait` helper gave up before the resource reached a final state.

    Nothing failed: the resource is still in progress, and `resource` holds it as last seen. Follow it with
    webhooks or wait again.
    """

    def __init__(self, message: str, *, resource: T) -> None:
        super().__init__(message)
        self.resource = resource
        """The resource as the last poll returned it."""


class WebhookVerificationError(OpusError):
    """A webhook's signature, timestamp or body did not verify. Answer the request with 400."""


_BY_STATUS: dict[int, type[OpusAPIError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    402: PaymentRequiredError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    422: UnprocessableEntityError,
    429: RateLimitError,
}


def _error_class_for(status: int) -> type[OpusAPIError]:
    return _BY_STATUS.get(status) or (InternalServerError if status >= 500 else OpusAPIError)


def parse_retry_after(value: str | None, now: float | None = None) -> float | None:
    """Seconds from a Retry-After header: delta seconds or an HTTP date."""
    if value is None or value.strip() == "":
        return None
    text = value.strip()
    if re.fullmatch(r"\d+", text):
        return float(text)
    try:
        at = parsedate_to_datetime(text).timestamp()
    except (TypeError, ValueError):
        return None
    return float(max(0, math.ceil(at - (time.time() if now is None else now))))


def _parse_problem(text: str) -> dict[str, Any] | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _text(problem: dict[str, Any], name: str) -> str | None:
    value = problem.get(name)
    return value if isinstance(value, str) else None


def _doc_url_of(problem: dict[str, Any]) -> str | None:
    kind = _text(problem, "type")
    if kind is not None and re.match(r"https?://", kind):
        return kind
    code = _text(problem, "code")
    return DOCS_ERRORS + code if code is not None else None


def _message_of(response: httpx.Response, problem: dict[str, Any]) -> str:
    text = (
        _text(problem, "detail")
        or _text(problem, "error")
        or _text(problem, "title")
        or response.reason_phrase
        or "request failed"
    )
    code = _text(problem, "code")
    return f"{response.status_code} {code}: {text}" if code else f"{response.status_code} {text}"


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def error_from_response(response: httpx.Response) -> OpusAPIError:
    """Builds the typed error of an error response from its status, headers and body."""
    problem = _parse_problem(response.text) or {}
    status = response.status_code
    retryable = problem.get("retryable")
    retry_after = _number(problem.get("retry_after"))
    details = problem.get("details")
    return _error_class_for(status)(
        _message_of(response, problem),
        status=status,
        code=_text(problem, "code"),
        error_type=_text(problem, "error_type"),
        request_id=_text(problem, "request_id") or response.headers.get("x-request-id"),
        retryable=retryable if isinstance(retryable, bool) else (status in (408, 429) or status >= 500),
        retry_after=retry_after if retry_after is not None else parse_retry_after(response.headers.get("retry-after")),
        hint=_text(problem, "hint"),
        details=details if isinstance(details, dict) else None,
        doc_url=_doc_url_of(problem),
        field=_text(problem, "field"),
        headers=response.headers,
        problem=problem or None,
    )
