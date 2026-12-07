"""Offline smoke test: the SDK's HTTP client is an httpx.MockTransport that plays the Opus API, the FAQ is the
starter's own with the local hashing embedder, and the webhook is signed here with a made-up secret."""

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

from app.embeddings import HashingEmbedder, OpenAICompatibleEmbedder
from app.faq import HOLD_MESSAGE
from app.main import create_app
from app.simulate import simulate
from app.store import VectorStore, load_faq

SECRET = "whsec_smoke_test_secret"
TESTDATA = Path(__file__).parents[2] / "testdata"
CONVERSATION = "conv_06gx78qz55y7fenx2fk23c3g34"
EVENT_ID = "evt_hny6ppjf7s6js6rt1yf8tz3bb8"
CONTEXT_PATH = f"/v1/conversations/{CONVERSATION}/context"
HANDOFF_PATH = f"/v1/conversations/{CONVERSATION}/handoff"
STORE = VectorStore(load_faq(), HashingEmbedder())


def event(text: str, channel: str = "telegram") -> str:
    """The test event of examples/testdata with the person's text and the channel."""
    body: dict[str, Any] = json.loads((TESTDATA / "message-received.json").read_text(encoding="utf-8"))
    body["data"]["object"] |= {"text": text, "channel": channel}
    body["data"]["conversation"]["channel"] = channel
    return json.dumps(body, ensure_ascii=False)


class FakeApi:
    """Plays the Opus API: the context of the event's conversation, with the stage's handoff state and send rights."""

    def __init__(self, handoff: str = "agent", can_send: bool = True, send_status: int = 202) -> None:
        self.requests: list[httpx.Request] = []
        self.handoff, self.can_send, self.send_status = handoff, can_send, send_status

    def context(self) -> dict[str, Any]:
        value: dict[str, Any] = json.loads((TESTDATA / "conversation-context.json").read_text(encoding="utf-8"))
        value["handoff"]["state"] = self.handoff
        if not self.can_send:
            value["capabilities"] |= {"can_send": False, "reason": "recipient_blocked", "allowed": []}
        return value

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path == CONTEXT_PATH:
            return httpx.Response(200, json=self.context())
        if path == HANDOFF_PATH:
            context = self.context()
            handoff = {**context["handoff"], "state": "human", "reason": json.loads(request.content)["reason"]}
            body = {"object": "conversation_handoff", "conversation": context["conversation"], "handoff": handoff}
            return httpx.Response(200, json=body)
        if path == "/v1/messages" and self.send_status == 409:
            body = {"code": "conversation_handed_off", "detail": "a person has it", "hint": "Hand it back first."}
            return httpx.Response(409, json=body)
        if path == "/v1/messages":
            message: dict[str, Any] = json.loads((TESTDATA / "message-received.json").read_text(encoding="utf-8"))
            sent = {**message["data"]["object"], "id": "msg_7m3qk2x9vb4n6p8r1s5t0w2y3z", "direction": "out"}
            return httpx.Response(202, json={**sent, "text": json.loads(request.content)["text"], "status": "queued"})
        if path == "/v1/accounts":
            data = [json.loads((Path(__file__).parent / "account.json").read_text(encoding="utf-8"))]
            return httpx.Response(200, json={"object": "list", "data": data, "has_more": False, "next_cursor": None})
        if path == "/v1/test_helpers/messages":
            body = {"object": "simulated_event", "kind": "message", "status": "queued", "account_id": "acct_1"}
            return httpx.Response(202, json={**body, "provider_id": "100000042:18", "from": "100000042"})
        return httpx.Response(404, json={"code": "not_found"})

    def lines(self) -> list[str]:
        return [f"{r.method} {r.url.path}" for r in self.requests]

    def body(self, index: int) -> Any:
        return json.loads(self.requests[index].content)

    def key(self, index: int) -> str:
        return self.requests[index].headers["idempotency-key"]


def opus_for(api: FakeApi) -> Iterator[Opus]:
    http = httpx.Client(transport=httpx.MockTransport(api))
    with Opus("opus_test_smoke", base_url="https://api.opus.test/v1", http_client=http, max_retries=0) as client:
        yield client
    http.close()


def signed(body: str, secret: str = SECRET) -> dict[str, str]:
    t = int(time.time())
    v1 = hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
    return {"content-type": "application/json", "opus-signature": f"t={t},v1={v1}"}


def deliver(api: FakeApi, body: str, secret: str = SECRET) -> int:
    for opus in opus_for(api):
        app = create_app(opus, STORE, SECRET)
        response = TestClient(app).post("/hooks/opus", content=body.encode(), headers=signed(body, secret))
        return int(response.status_code)
    raise AssertionError("no client")


@pytest.fixture
def api() -> FakeApi:
    return FakeApi()


def test_hook_answers_from_the_faq_once_per_event(api: FakeApi) -> None:
    assert deliver(api, event("Хүргэлт хэд хоног вэ?")) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}", "POST /v1/messages"]
    assert api.requests[0].url.params["messages"] == "1"
    answer = next(e.answer for e in STORE.entries if e.id == "delivery_time")
    assert api.body(1) == {"conversation": CONVERSATION, "text": answer}
    assert api.key(1) == f"faq-{EVENT_ID}"


def test_hook_below_the_threshold_holds_then_hands_off(api: FakeApi) -> None:
    assert deliver(api, event("Цаг агаар ямар байна?")) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}", "POST /v1/messages", f"POST {HANDOFF_PATH}"]
    assert api.body(1) == {"conversation": CONVERSATION, "text": HOLD_MESSAGE}
    assert api.key(1) == f"faq-hold-{EVENT_ID}"
    assert api.body(2)["reason"].startswith("No FAQ answer: best match hours scored")
    assert api.key(2) == f"handoff-{EVENT_ID}"


def test_hook_hands_off_at_once_when_the_person_asks_for_one(api: FakeApi) -> None:
    assert deliver(api, event("Хүнтэй ярьмаар байна")) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}", f"POST {HANDOFF_PATH}"]
    assert api.body(1) == {"reason": "The customer asked for a person."}


@pytest.mark.parametrize("stage", [{"handoff": "human"}, {"can_send": False}])
def test_hook_stays_out_of_a_conversation_a_person_has_or_that_cannot_take_text(stage: dict[str, Any]) -> None:
    api = FakeApi(**stage)
    assert deliver(api, event("Хүргэлт хэд хоног вэ?")) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}"]


def test_hook_on_sms_sends_the_short_answer(api: FakeApi) -> None:
    assert deliver(api, event("QPay-ээр төлж болох уу?", channel="sms")) == 204
    payment = next(e for e in STORE.entries if e.id == "payment")
    assert api.body(1)["text"] == payment.sms


def test_hook_ends_the_delivery_when_the_api_refuses_on_purpose() -> None:
    api = FakeApi(send_status=409)
    assert deliver(api, event("Хүргэлт хэд хоног вэ?")) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}", "POST /v1/messages"]


def test_hook_skips_a_message_without_text(api: FakeApi) -> None:
    assert deliver(api, event("")) == 204
    assert api.requests == []


def test_hook_refuses_a_delivery_that_does_not_verify_and_calls_nothing(api: FakeApi) -> None:
    assert deliver(api, event("Хүргэлт хэд хоног вэ?"), secret="whsec_wrong") == 400
    assert api.requests == []


def test_simulate_writes_to_the_test_account(api: FakeApi) -> None:
    for opus in opus_for(api):
        assert "acct_" in simulate(opus, "Хүргэлт хэд хоног вэ?", channel="messenger")
    assert api.lines() == ["GET /v1/accounts", "POST /v1/test_helpers/messages"]
    assert api.requests[0].url.params["provider"] == "facebook_page"
    assert api.body(1)["text"] == "Хүргэлт хэд хоног вэ?"


def test_openai_compatible_embedder_posts_the_texts_and_orders_by_index() -> None:
    seen: list[Any] = []

    def llm(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), request.headers["authorization"], json.loads(request.content)))
        data = [{"index": 1, "embedding": [0.0, 2.0]}, {"index": 0, "embedding": [3.0, 4.0]}]
        return httpx.Response(200, json={"object": "list", "data": data})

    http = httpx.Client(transport=httpx.MockTransport(llm))
    embedder = OpenAICompatibleEmbedder(base_url="https://llm.test/v1/", api_key="sk-test", model="m", http_client=http)
    assert embedder.embed(["a", "b"]) == [[0.6, 0.8], [0.0, 1.0]]
    assert seen == [("https://llm.test/v1/embeddings", "Bearer sk-test", {"model": "m", "input": ["a", "b"]})]
    assert embedder.dimensions == 2
