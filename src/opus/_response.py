"""What a response's headers say about it."""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class RateLimit:
    """The rate limit of the key as the last response reported it."""

    limit: int
    """Requests allowed per window."""
    remaining: int
    """Requests left in the current window."""
    reset: int
    """Seconds until the window resets."""


@dataclass(frozen=True)
class APIResponse:
    """The HTTP response behind a result, with the headers the API describes it by."""

    http_response: httpx.Response
    request_id: str | None
    """`X-Request-Id`: quote it when asking for support."""
    api_version: str | None
    """The `Opus-Version` the API served the request with."""
    rate_limit: RateLimit | None
    idempotent_replayed: bool
    """True when the API replayed the stored response of an earlier request with the same Idempotency-Key."""

    @property
    def status_code(self) -> int:
        return self.http_response.status_code

    @property
    def headers(self) -> httpx.Headers:
        return self.http_response.headers


def _header_int(headers: httpx.Headers, name: str) -> int | None:
    value = headers.get(name)
    return int(value) if value is not None and re.fullmatch(r"\d+", value) else None


def rate_limit_of(headers: httpx.Headers) -> RateLimit | None:
    limit = _header_int(headers, "x-ratelimit-limit")
    remaining = _header_int(headers, "x-ratelimit-remaining")
    reset = _header_int(headers, "x-ratelimit-reset")
    if limit is None or remaining is None or reset is None:
        return None
    return RateLimit(limit=limit, remaining=remaining, reset=reset)


def describe_response(response: httpx.Response) -> APIResponse:
    return APIResponse(
        http_response=response,
        request_id=response.headers.get("x-request-id"),
        api_version=response.headers.get("opus-version"),
        rate_limit=rate_limit_of(response.headers),
        idempotent_replayed=response.headers.get("idempotent-replayed") == "true",
    )
