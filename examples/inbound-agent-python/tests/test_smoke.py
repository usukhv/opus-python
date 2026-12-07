"""Offline smoke test: the SDK's HTTP client is an httpx.MockTransport that plays the Opus API, the model is a fake,
and the webhook is signed here with a made-up secret."""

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
from app.model import AgentDecision, AgentInput, Handoff, ModelFn, Reply, TranscriptLine
from app.openai_compatible import chat_completions_model
from app.simulate import simulate

SECRET = "whsec_smoke_test_secret"
TESTDATA = Path(__file__).parents[2] / "testdata"
EVENT = (TESTDATA / "message-received.json").read_text(encoding="utf-8")
CONVERSATION = "conv_06gx78qz55y7fenx2fk23c3g34"
EVENT_ID = "evt_hny6ppjf7s6js6rt1yf8tz3bb8"
CONTEXT_PATH = f"/v1/conversations/{CONVERSATION}/context"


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
        if path.endswith("/handoff"):
            context = self.context()
            handoff = {**context["handoff"], "state": "human", "reason": "asks for a refund"}
            body = {"object": "conversation_handoff", "conversation": context["conversation"], "handoff": handoff}
            return httpx.Response(200, json=body)
        if path == "/v1/messages" and self.send_status == 409:
            body = {"code": "conversation_handed_off", "detail": "a person has it", "hint": "Suggest a draft instead."}
            return httpx.Response(409, json=body)
        if path == "/v1/messages":
            message: dict[str, Any] = json.loads(EVENT)["data"]["object"]
            return httpx.Response(202, json={**message, "id": "msg_7m3qk2x9vb4n6p8r1s5t0w2y3z", "direction": "out"})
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


class FakeModel:
    def __init__(self, decision: AgentDecision) -> None:
        self.decision = decision
        self.inputs: list[AgentInput] = []

    def __call__(self, model_input: AgentInput) -> AgentDecision:
        self.inputs.append(model_input)
        return self.decision


@pytest.fixture
def api() -> FakeApi:
    return FakeApi()


def opus_for(api: FakeApi) -> Iterator[Opus]:
    http = httpx.Client(transport=httpx.MockTransport(api))
    with Opus("opus_test_smoke", base_url="https://api.opus.test/v1", http_client=http, max_retries=0) as client:
        yield client
    http.close()


def signed(body: str, secret: str = SECRET) -> dict[str, str]:
    t = int(time.time())
    v1 = hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
    return {"content-type": "application/json", "opus-signature": f"t={t},v1={v1}"}


def deliver(api: FakeApi, model: ModelFn, mode: str = "send", secret: str = SECRET) -> int:
    for opus in opus_for(api):
        app = create_app(opus, model, SECRET, "suggest" if mode == "suggest" else "send")
        response = TestClient(app).post("/hooks/opus", content=EVENT, headers=signed(EVENT, secret))
        return int(response.status_code)
    raise AssertionError("no client")


def test_hook_reads_the_context_asks_the_model_and_replies_once_per_event(api: FakeApi) -> None:
    model = FakeModel(Reply("It ships today."))
    assert deliver(api, model) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}", "POST /v1/messages"]
    assert api.requests[0].url.params["messages"] == "20"
    assert api.body(1) == {"conversation": CONVERSATION, "text": "It ships today."}
    assert api.requests[1].headers["idempotency-key"] == f"reply-{EVENT_ID}"
    assert model.inputs[0].transcript == [TranscriptLine("customer", "Is my order ready?")]
    assert "under 4096 characters" in model.inputs[0].instructions


def test_hook_in_suggest_mode_stores_the_reply_as_a_draft() -> None:
    api = FakeApi(handoff="human")
    assert deliver(api, FakeModel(Reply("Draft")), mode="suggest") == 204
    assert api.body(1) == {"conversation": CONVERSATION, "text": "Draft", "mode": "suggest"}


def test_hook_hands_the_conversation_to_a_person_when_the_model_asks(api: FakeApi) -> None:
    assert deliver(api, FakeModel(Handoff("asks for a refund"))) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}", f"POST /v1/conversations/{CONVERSATION}/handoff"]
    assert api.body(1) == {"reason": "asks for a refund"}
    assert api.requests[1].headers["idempotency-key"] == f"handoff-{EVENT_ID}"


@pytest.mark.parametrize("stage", [{"handoff": "human"}, {"can_send": False}])
def test_hook_stays_out_of_a_conversation_a_person_has_or_that_cannot_take_text(stage: dict[str, Any]) -> None:
    api, model = FakeApi(**stage), FakeModel(Reply("x"))
    assert deliver(api, model) == 204
    assert api.lines() == [f"GET {CONTEXT_PATH}"]
    assert model.inputs == []


def test_hook_ends_the_delivery_when_the_api_refuses_on_purpose() -> None:
    assert deliver(FakeApi(send_status=409), FakeModel(Reply("x"))) == 204


def test_hook_refuses_a_delivery_that_does_not_verify_and_calls_nothing(api: FakeApi) -> None:
    assert deliver(api, FakeModel(Reply("x")), secret="whsec_wrong") == 400
    assert api.requests == []


def test_simulate_writes_to_the_test_telegram_bot(api: FakeApi) -> None:
    for opus in opus_for(api):
        assert "acct_" in simulate(opus, "Hello")
    assert api.lines() == ["GET /v1/accounts", "POST /v1/test_helpers/messages"]


def test_openai_compatible_model_decides_by_the_tool_call() -> None:
    seen: list[Any] = []

    def llm(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        call = {"function": {"name": "reply", "arguments": json.dumps({"text": "Hello!"})}}
        return httpx.Response(200, json={"choices": [{"message": {"content": None, "tool_calls": [call]}}]})

    http = httpx.Client(transport=httpx.MockTransport(llm))
    model = chat_completions_model(base_url="https://llm.test/v1", api_key="sk-test", model="m", http_client=http)
    assert model(AgentInput("Be brief.", [TranscriptLine("customer", "Hi")])) == Reply("Hello!")
    assert seen[0]["tool_choice"] == "required"
    assert seen[0]["messages"] == [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Hi"}]


def test_openai_compatible_model_hands_off_after_its_attempts_fail() -> None:
    attempts: list[int] = []

    def down(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(503)

    http = httpx.Client(transport=httpx.MockTransport(down))
    model = chat_completions_model(base_url="https://llm.test", api_key="k", model="m", backoff=0, http_client=http)
    assert model(AgentInput("x", [])) == Handoff("the assistant is unavailable")
    assert len(attempts) == 3
