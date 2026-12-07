"""Test helpers: a recording mock API over httpx.MockTransport, response builders and a fake clock."""

from __future__ import annotations

import json
import types
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, Union, get_args, get_origin

import httpx
import pytest

from opus import AsyncOpus, Opus, OpusModel

REQUEST_ID = "req_5hT9kQ2mXw8LrB3nVc7ZdP4s"

Reply = httpx.Response | Exception | Callable[[httpx.Request], httpx.Response]


@dataclass
class MockAPI:
    """Records each request and answers with the next reply in order; the last reply repeats."""

    replies: list[Reply]
    calls: list[httpx.Request] = field(default_factory=list)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        if not self.replies:
            raise AssertionError("no reply configured")
        reply = self.replies[min(len(self.calls) - 1, len(self.replies) - 1)]
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, httpx.Response):
            # A fresh response each time: one Response object cannot be read twice across clients.
            return httpx.Response(reply.status_code, headers=reply.headers, content=reply.content)
        return reply(request)

    def body(self, index: int = -1) -> Any:
        return json.loads(self.calls[index].content)

    def query(self, index: int = -1) -> dict[str, str]:
        return dict(self.calls[index].url.params)

    def path(self, index: int = -1) -> str:
        return self.calls[index].url.raw_path.decode("ascii").split("?")[0]


def mock_api(*replies: Reply) -> MockAPI:
    return MockAPI(list(replies))


def client(api: MockAPI, **options: Any) -> Opus:
    http_client = httpx.Client(transport=httpx.MockTransport(api))
    return Opus(options.pop("api_key", "opus_test_key"), http_client=http_client, **options)


def async_client(api: MockAPI, **options: Any) -> AsyncOpus:
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(api))
    return AsyncOpus(options.pop("api_key", "opus_test_key"), http_client=http_client, **options)


def json_response(body: Any, status: int = 200, headers: dict[str, str] | None = None) -> httpx.Response:
    base = {"content-type": "application/json", "x-request-id": REQUEST_ID, "opus-version": "2026-12-01"}
    return httpx.Response(status, headers={**base, **(headers or {})}, content=json.dumps(body).encode())


def problem(
    status: int, code: str, extra: dict[str, Any] | None = None, headers: dict[str, str] | None = None
) -> httpx.Response:
    """An error response as the API sends it: every member present, null when it does not apply."""
    body = {
        "type": f"https://docs.opus.mn/errors/{code}",
        "title": code,
        "status": status,
        "detail": f"detail of {code}",
        "instance": REQUEST_ID,
        "code": code,
        "error_type": "invalid_request",
        "request_id": REQUEST_ID,
        "retryable": False,
        "retry_after": None,
        "field": None,
        "hint": None,
        "details": None,
        "platform": None,
        "error": f"detail of {code}",
        **(extra or {}),
    }
    base = {"content-type": "application/problem+json", "x-request-id": REQUEST_ID}
    return httpx.Response(status, headers={**base, **(headers or {})}, content=json.dumps(body).encode())


def list_body(data: list[Any], next_cursor: str | None = None) -> dict[str, Any]:
    return {"object": "list", "data": data, "has_more": next_cursor is not None, "next_cursor": next_cursor}


def _sample_value(annotation: Any) -> Any:
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Literal:
        return args[0]
    if origin in (Union, types.UnionType):
        if type(None) in args:
            return None
        literals = [arg for arg in args if get_origin(arg) is Literal]
        return _sample_value(literals[0] if literals else args[0])
    if origin in (list, dict):
        return origin()
    if isinstance(annotation, type) and issubclass(annotation, OpusModel):
        return sample(annotation)
    if annotation is bool:
        return False
    if annotation in (int, float):
        return 0
    if annotation is str:
        return "x"
    return None


def sample(model: type[OpusModel], **overrides: Any) -> dict[str, Any]:
    """The smallest body the model accepts, built from its required members, so tests follow the generated models."""
    body = {
        info.alias or name: _sample_value(info.annotation)
        for name, info in model.model_fields.items()
        if info.is_required()
    }
    return {**body, **overrides}


class FakeClock:
    """Replaces the SDK's clock and sleeps: a sleep advances the time at once and is recorded."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    async def async_sleep(self, seconds: float) -> None:
        self.sleep(seconds)


def install_clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    clock = FakeClock()
    monkeypatch.setattr("opus._time.monotonic", clock.monotonic)
    monkeypatch.setattr("opus._time.sleep", clock.sleep)
    monkeypatch.setattr("opus._time.async_sleep", clock.async_sleep)
    return clock
