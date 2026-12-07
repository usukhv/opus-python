"""The FastAPI dependency: 400 on a bad signature, 413 on an oversized body, the typed event otherwise."""

# No `from __future__ import annotations` here: FastAPI resolves the route's annotations at runtime, and the
# dependency below is a local of the function that builds the app.
import asyncio
import time
from collections.abc import Iterator
from typing import Annotated, Any

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from opus import Event, OpusError, UnknownEvent
from opus import types as t
from opus.fastapi import MAX_WEBHOOK_BODY_BYTES, webhook_event

from .test_webhook_toolkit import NOW, OLD_SECRET, PING, SECRET, delivery_headers, event_body


@pytest.fixture(autouse=True)
def _frozen_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "time", lambda: float(NOW))


def app_with(dependency: Any, seen: list[Event]) -> TestClient:
    app = FastAPI()

    @app.post("/hooks/opus", status_code=204)
    async def hook(event: Annotated[Event, Depends(dependency)]) -> None:
        seen.append(event)

    return TestClient(app, raise_server_exceptions=True)


def test_route_receives_the_typed_event() -> None:
    seen: list[Event] = []
    http = app_with(webhook_event([SECRET, OLD_SECRET]), seen)
    for secrets in ([SECRET], [OLD_SECRET], [SECRET, OLD_SECRET]):
        response = http.post("/hooks/opus", content=PING.encode(), headers=delivery_headers(PING, secrets))
        assert response.status_code == 204
    assert [type(event) for event in seen] == [t.TestPingEvent] * 3

    unknown = event_body(type="conversation.blocked", data={"object": {"object": "x"}})
    assert http.post("/hooks/opus", content=unknown.encode(), headers=delivery_headers(unknown, [SECRET])).is_success
    assert isinstance(seen[-1], UnknownEvent)


def test_bad_signature_answers_400_and_the_route_does_not_run() -> None:
    seen: list[Event] = []
    http = app_with(webhook_event(SECRET), seen)
    headers = delivery_headers(PING, [SECRET])
    tampered = http.post("/hooks/opus", content=PING.replace("ping", "pong").encode(), headers=headers)
    unsigned = http.post("/hooks/opus", content=PING.encode())
    stale = http.post("/hooks/opus", content=PING.encode(), headers=delivery_headers(PING, [SECRET], NOW - 301))
    other = http.post("/hooks/opus", content=PING.encode(), headers=delivery_headers(PING, [OLD_SECRET]))
    assert [r.status_code for r in (tampered, unsigned, stale, other)] == [400, 400, 400, 400]
    assert "No signature matches" in tampered.json()["detail"]
    assert seen == []


def test_tolerance_and_the_environment_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Event] = []
    monkeypatch.setenv("OPUS_WEBHOOK_SECRET", f"{OLD_SECRET},{SECRET}")
    http = app_with(webhook_event(tolerance_seconds=900), seen)
    headers = delivery_headers(PING, [SECRET], NOW - 600)
    assert http.post("/hooks/opus", content=PING.encode(), headers=headers).status_code == 204

    monkeypatch.delenv("OPUS_WEBHOOK_SECRET")
    with pytest.raises(OpusError, match="No webhook secret"):
        http.post("/hooks/opus", content=PING.encode(), headers=headers)


def test_oversized_body_with_a_content_length_answers_413_before_verifying() -> None:
    seen: list[Event] = []
    http = app_with(webhook_event(SECRET), seen)
    big = b"x" * (MAX_WEBHOOK_BODY_BYTES + 1)
    response = http.post("/hooks/opus", content=big, headers=delivery_headers(PING, [SECRET]))
    assert response.request.headers["content-length"] == str(len(big))
    assert response.status_code == 413
    assert response.json() == {"detail": "body too large"}
    assert seen == []


def test_oversized_body_without_a_content_length_answers_413_once_the_count_passes_the_cap() -> None:
    seen: list[Event] = []
    http = app_with(webhook_event(SECRET, max_body_bytes=1000), seen)
    sent = 0

    def chunks() -> Iterator[bytes]:
        nonlocal sent
        for _ in range(50):
            sent += 100
            yield b"x" * 100

    response = http.post("/hooks/opus", content=chunks(), headers=delivery_headers(PING, [SECRET]))
    assert "content-length" not in response.request.headers
    assert response.status_code == 413
    assert seen == []


def test_understated_content_length_does_not_get_a_large_body_through() -> None:
    seen: list[Event] = []
    dependency = webhook_event(SECRET, max_body_bytes=1000)

    class Lying:
        """A request whose Content-Length says less than its stream carries."""

        def __init__(self) -> None:
            self.headers = {**delivery_headers(PING, [SECRET]), "content-length": "10"}

        async def stream(self) -> Any:
            for _ in range(50):
                yield b"x" * 100

    with pytest.raises(HTTPException) as caught:
        asyncio.run(dependency(Lying()))  # type: ignore[arg-type]
    assert caught.value.status_code == 413
    assert seen == []


def test_body_of_exactly_the_cap_is_read_and_then_judged_by_its_signature() -> None:
    http = app_with(webhook_event(SECRET, max_body_bytes=len(PING.encode())), [])
    assert http.post("/hooks/opus", content=PING.encode(), headers=delivery_headers(PING, [SECRET])).status_code == 204
    smaller = app_with(webhook_event(SECRET, max_body_bytes=len(PING.encode()) - 1), [])
    response = smaller.post("/hooks/opus", content=PING.encode(), headers=delivery_headers(PING, [SECRET]))
    assert response.status_code == 413
