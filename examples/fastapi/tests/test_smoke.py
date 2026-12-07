"""Offline smoke test: the SDK's HTTP client is an httpx.MockTransport that plays the Opus API, and the webhook is
signed here with a made-up secret."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from opus import Opus

from app.main import create_app
from app.reply import REPLY
from app.simulate import simulate

SECRET = "whsec_smoke_test_secret"
EVENT = (Path(__file__).parents[2] / "testdata" / "message-received.json").read_text(encoding="utf-8")
ACCOUNT = "acct_bnqgmf4f1s58qcx45xqkr7cy20"


class FakeApi:
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path == "/v1/messages":
            return httpx.Response(202, json=queued_reply())
        if path == "/v1/accounts":
            return httpx.Response(
                200, json={"object": "list", "data": [account()], "has_more": False, "next_cursor": None}
            )
        if path == "/v1/test_helpers/messages":
            simulated = {"object": "simulated_event", "kind": "message", "status": "queued", "account_id": ACCOUNT}
            return httpx.Response(202, json={**simulated, "provider_id": "100000042:18", "from": "100000042"})
        return httpx.Response(404, json={"code": "not_found"})

    def body(self, index: int) -> Any:
        return json.loads(self.requests[index].content)


def queued_reply() -> dict[str, Any]:
    """The reply as POST /v1/messages answers it: the message of the event, turned into an outbound one."""
    message: dict[str, Any] = json.loads(EVENT)["data"]["object"]
    out = {
        "id": "msg_7m3qk2x9vb4n6p8r1s5t0w2y3z",
        "direction": "out",
        "source": "api",
        "status": "queued",
        "text": REPLY,
    }
    return {**message, **out, "provider_id": None}


def account() -> dict[str, Any]:
    """A simulated Telegram account, as GET /v1/accounts lists it in test mode."""
    data: dict[str, Any] = json.loads((Path(__file__).parent / "account.json").read_text(encoding="utf-8"))
    return data


@pytest.fixture
def api() -> Iterator[FakeApi]:
    yield FakeApi()


@pytest.fixture
def opus(api: FakeApi) -> Iterator[Opus]:
    http = httpx.Client(transport=httpx.MockTransport(api))
    with Opus("opus_test_smoke", base_url="https://api.opus.test/v1", http_client=http, max_retries=0) as client:
        yield client
    http.close()


def signed(body: str, secret: str = SECRET) -> dict[str, str]:
    t = int(time.time())
    v1 = hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
    return {"content-type": "application/json", "opus-signature": f"t={t},v1={v1}"}


def test_hook_answers_a_signed_message_received_in_its_conversation_once_per_event(api: FakeApi, opus: Opus) -> None:
    client = TestClient(create_app(opus, SECRET))
    response = client.post("/hooks/opus", content=EVENT, headers=signed(EVENT))
    assert response.status_code == 204
    assert [r.url.path for r in api.requests] == ["/v1/messages"]
    assert api.body(0) == {"conversation": "conv_06gx78qz55y7fenx2fk23c3g34", "text": REPLY}
    assert api.requests[0].headers["authorization"] == "Bearer opus_test_smoke"
    assert api.requests[0].headers["idempotency-key"] == "reply-evt_hny6ppjf7s6js6rt1yf8tz3bb8"


def test_hook_refuses_a_delivery_that_does_not_verify_and_sends_nothing(api: FakeApi, opus: Opus) -> None:
    client = TestClient(create_app(opus, SECRET))
    response = client.post("/hooks/opus", content=EVENT, headers=signed(EVENT, "whsec_wrong"))
    assert response.status_code == 400
    assert api.requests == []


def test_hook_ignores_events_other_than_message_received(api: FakeApi, opus: Opus) -> None:
    other = json.dumps({**json.loads(EVENT), "type": "message.sent"})
    response = TestClient(create_app(opus, SECRET)).post("/hooks/opus", content=other, headers=signed(other))
    assert response.status_code == 204
    assert api.requests == []


def test_simulate_writes_to_the_test_telegram_bot(api: FakeApi, opus: Opus) -> None:
    assert ACCOUNT in simulate(opus, "Hello")
    assert [(r.method, r.url.path, r.url.query.decode()) for r in api.requests] == [
        ("GET", "/v1/accounts", "provider=telegram"),
        ("POST", "/v1/test_helpers/messages", ""),
    ]
    assert api.body(1) == {"account_id": ACCOUNT, "name": "Bold", "text": "Hello"}
