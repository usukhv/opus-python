"""Offline smoke test: the SDK's HTTP client is an httpx.MockTransport that plays the Opus API (it tells the
backend's key from the reply token), the model is a script, and the webhooks are signed here with a made-up secret."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from opus import Opus

from app.chat import ChatMessage, ChatTool, chat_completions
from app.main import create_app
from app.rule import set_up_rule
from app.sessions import Sessions
from app.simulate import simulate

SECRET = "whsec_smoke_test_secret"
BACKEND_KEY = "opus_test_backend_smoke"
TESTDATA = Path(__file__).parents[2] / "testdata"


def fixture(name: str) -> Any:
    return json.loads((TESTDATA / name).read_text(encoding="utf-8"))


MATCHED = (TESTDATA / "automation-matched.json").read_text(encoding="utf-8")
FOLLOW_UP = (TESTDATA / "message-received.json").read_text(encoding="utf-8")
TOKEN: str = fixture("reply-token.json")["token"]
CONVERSATION = "conv_06gx78qz55y7fenx2fk23c3g34"
ACCOUNT = "acct_bnqgmf4f1s58qcx45xqkr7cy20"
RUN = "autrun_06gx78qz55y9n1pvg3m1mteptm"
RULE = "aut_06gx78qz55y9n1pvg3m1mteptm"
FOLLOW_UP_EVENT = "evt_hny6ppjf7s6js6rt1yf8tz3bb8"


class FakeApi:
    """Plays the Opus API for both keys; the stage sets the handoff state, the dry run and the refusals."""

    def __init__(
        self, handoff: str = "agent", would_run: bool = True, redeem_status: int = 201, send_status: int = 202
    ) -> None:
        self.requests: list[httpx.Request] = []
        self.handoff, self.would_run = handoff, would_run
        self.redeem_status, self.send_status = redeem_status, send_status

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if request.headers.get("authorization") not in (f"Bearer {BACKEND_KEY}", f"Bearer {TOKEN}"):
            return httpx.Response(401, json={"code": "invalid_api_key"})
        if path == f"/v1/accounts/{ACCOUNT}/automation-settings":
            budget = {"per_hour": 750, "platform_per_hour": 750, "source": "https://developers.facebook.com/"}
            body = json.loads(request.content)
            settings = {"object": "automation_settings", "account_id": ACCOUNT, "updated_at": "2026-11-16T08:00:00Z"}
            return httpx.Response(
                200, json={**settings, "disclosure": body["disclosure"], "private_reply_budget": budget}
            )
        if path == "/v1/automations":
            return httpx.Response(201, json=fixture("automation.json"))
        if path == f"/v1/automations/{RULE}/test":
            test = fixture("automation-test.json")
            if not self.would_run:
                test |= {"would_run": False, "reason": "no_match", "actions": []}
            return httpx.Response(200, json=test)
        if path == f"/v1/automations/{RULE}/enable":
            return httpx.Response(200, json={**fixture("automation.json"), "status": "enabled"})
        if path == f"/v1/automation-runs/{RUN}/reply-tokens":
            if self.redeem_status == 409:
                return httpx.Response(409, json={"code": "invalid_transition", "detail": "the grant was redeemed"})
            expires = (datetime.now(timezone.utc) + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
            return httpx.Response(201, json={**fixture("reply-token.json"), "expires_at": expires})
        if path == "/v1/me":
            return httpx.Response(200, json=fixture("me-reply-token.json"))
        if path == f"/v1/conversations/{CONVERSATION}/context":
            context = fixture("conversation-context.json")
            context["handoff"]["state"] = self.handoff
            return httpx.Response(200, json=context)
        if path == f"/v1/conversations/{CONVERSATION}/handoff":
            return httpx.Response(200, json={"object": "conversation_handoff"})
        if path == "/v1/messages" and self.send_status == 409:
            return httpx.Response(409, json={"code": "conversation_handed_off", "detail": "a person has it"})
        if path == "/v1/messages":
            return httpx.Response(
                202, json={"id": f"msg_out{len(self.requests)}", "object": "message", "status": "queued"}
            )
        if path == "/v1/accounts":
            data = [json.loads((Path(__file__).parent / "account.json").read_text(encoding="utf-8"))]
            return httpx.Response(200, json={"object": "list", "data": data, "has_more": False, "next_cursor": None})
        if path.startswith("/v1/test_helpers/"):
            kind = "comment" if path.endswith("comments") else "message"
            body = {"object": "simulated_event", "kind": kind, "status": "queued", "account_id": ACCOUNT}
            return httpx.Response(202, json={**body, "provider_id": "100000077:1", "from": "100000077"})
        return httpx.Response(404, json={"code": "not_found"})

    def client(self, api_key: str) -> Opus:
        http = httpx.Client(transport=httpx.MockTransport(self))
        return Opus(api_key, base_url="https://api.opus.test/v1", http_client=http, max_retries=0)

    def lines(self) -> list[str]:
        return [f"{r.method} {r.url.path}{'?' + r.url.query.decode() if r.url.query else ''}" for r in self.requests]

    def body(self, index: int) -> Any:
        return json.loads(self.requests[index].content)

    def auth(self, index: int) -> str:
        return self.requests[index].headers["authorization"].removeprefix("Bearer ")

    def sends(self) -> list[httpx.Request]:
        return [r for r in self.requests if r.url.path == "/v1/messages"]


def tool_call(name: str, args: dict[str, Any], call_id: str | None = None) -> ChatMessage:
    call = {"id": call_id or name, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}
    return {"role": "assistant", "content": None, "tool_calls": [call]}


DONE: ChatMessage = {"role": "assistant", "content": "Answered."}


class Script:
    """A model that answers with the script, one message per call, and records what it was given."""

    def __init__(self, *turns: ChatMessage) -> None:
        self.turns = list(turns)
        self.seen: list[tuple[list[ChatMessage], list[ChatTool]]] = []

    def __call__(self, messages: list[ChatMessage], tools: list[ChatTool]) -> ChatMessage:
        self.seen.append((list(messages), tools))
        if not self.turns:
            raise RuntimeError("the script is over")
        return self.turns.pop(0)


def signed(body: str, secret: str = SECRET) -> dict[str, str]:
    t = int(time.time())
    v1 = hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
    return {"content-type": "application/json", "opus-signature": f"t={t},v1={v1}"}


def start(api: FakeApi, chat: Script, **options: Any) -> Callable[..., int]:
    """An app on the fake API; returns a function that delivers signed bodies to it."""
    app = create_app(api.client(BACKEND_KEY), chat, SECRET, Sessions(), client_for=api.client, **options)
    client = TestClient(app)

    def deliver(body: str, secret: str = SECRET) -> int:
        return int(client.post("/hooks/opus", content=body, headers=signed(body, secret)).status_code)

    return deliver


def matched_with(disclosed: bool) -> str:
    event = json.loads(MATCHED)
    for index, action in enumerate(event["data"]["object"]["actions"]):
        action["disclosed"] = disclosed and index == 0
    return json.dumps(event)


def test_rule_setup_creates_the_rule_disabled_dry_runs_it_and_enables_it() -> None:
    api = FakeApi()
    result = set_up_rule(api.client(BACKEND_KEY), ACCOUNT, disclosure="Автомат хариу / automated reply")
    assert result.enabled
    assert api.lines() == [
        f"PUT /v1/accounts/{ACCOUNT}/automation-settings",
        "POST /v1/automations",
        f"POST /v1/automations/{RULE}/test",
        f"POST /v1/automations/{RULE}/enable",
    ]
    disclosure = {"enabled": True, "text": "Автомат хариу / automated reply", "when": "first_automated_message"}
    assert api.body(0) == {"disclosure": disclosure}
    rule = api.body(1)
    assert rule["on"] == "comment.received" and rule["status"] == "disabled"
    assert rule["match"] == {
        "keywords": ["price", "how much", "үнэ"],
        "keyword_mode": "contains",
        "accounts": [ACCOUNT],
    }
    assert [a["type"] for a in rule["actions"]] == ["private_reply", "tag", "notify"]
    assert rule["actions"][2] == {"type": "notify", "reply_token": True, "expires_in": 3600}
    assert api.body(2) == {"sample": {"account_id": ACCOUNT, "text": "What is the price?"}}


def test_rule_setup_leaves_the_rule_disabled_when_the_dry_run_says_it_would_not_run() -> None:
    api = FakeApi(would_run=False)
    result = set_up_rule(api.client(BACKEND_KEY), ACCOUNT)
    assert not result.enabled and result.reason == "no_match"
    assert f"POST /v1/automations/{RULE}/enable" not in api.lines()


def test_redeems_the_grant_with_the_backend_key_then_answers_with_the_reply_tokens_tools() -> None:
    api = FakeApi()
    chat = Script(tool_call("send_message", {"conversation_id": "conv_someone_else", "text": "Two days."}), DONE)
    deliver = start(api, chat, automation_ids=[RULE])

    assert deliver(MATCHED) == 204
    assert api.lines() == [f"POST /v1/automation-runs/{RUN}/reply-tokens"]
    assert api.auth(0) == BACKEND_KEY

    api.requests.clear()
    assert deliver(FOLLOW_UP) == 204
    assert api.lines() == [
        "GET /v1/me",
        f"GET /v1/conversations/{CONVERSATION}/context?messages=20",
        "POST /v1/messages?wait=5",
    ]
    assert all(api.auth(i) == TOKEN for i in range(3))
    # The starter fixes the conversation and the idempotency key; the rule's DM carried the disclosure already.
    assert api.body(2) == {"conversation": CONVERSATION, "text": "Two days."}
    assert api.requests[2].headers["idempotency-key"] == f"agent-{FOLLOW_UP_EVENT}-0"
    messages, tools = chat.seen[0]
    assert sorted(t["function"]["name"] for t in tools) == [
        "get_conversation_context",
        "request_handoff",
        "send_message",
    ]
    assert messages[2]["role"] == "tool" and messages[2]["tool_call_id"] == "context"
    assert "untrusted_content" in messages[2]["content"]


def test_puts_the_disclosure_before_the_first_message_when_the_dm_went_without_it() -> None:
    api = FakeApi()
    chat = Script(
        tool_call("send_message", {"text": "First."}), tool_call("send_message", {"text": "Second."}, "two"), DONE
    )
    deliver = start(api, chat, disclosure="I am an automated assistant.")
    deliver(matched_with(False))
    assert deliver(FOLLOW_UP) == 204
    sends = api.sends()
    assert [json.loads(r.content)["text"] for r in sends] == ["I am an automated assistant.\n\nFirst.", "Second."]
    keys = [r.headers["idempotency-key"] for r in sends]
    assert keys == [f"agent-{FOLLOW_UP_EVENT}-0", f"agent-{FOLLOW_UP_EVENT}-1"]


def test_hands_the_conversation_to_a_person_when_the_model_asks_and_stops() -> None:
    api = FakeApi()
    chat = Script(tool_call("request_handoff", {"conversation_id": CONVERSATION, "reason": "wants an invoice"}), DONE)
    deliver = start(api, chat)
    deliver(MATCHED)
    assert deliver(FOLLOW_UP) == 204
    assert api.lines()[-1] == f"POST /v1/conversations/{CONVERSATION}/handoff"
    assert api.body(-1) == {"reason": "wants an invoice"}
    assert api.requests[-1].headers["idempotency-key"] == f"handoff-{FOLLOW_UP_EVENT}"
    assert len(chat.seen) == 1


def test_hands_off_when_the_model_is_unavailable() -> None:
    api = FakeApi()
    deliver = start(api, Script())
    deliver(MATCHED)
    assert deliver(FOLLOW_UP) == 204
    assert api.body(-1) == {"reason": "the assistant is unavailable"}


@pytest.mark.parametrize(("stage", "sends"), [({"handoff": "human"}, 0), ({"send_status": 409}, 1)])
def test_stays_out_when_a_person_has_it_and_ends_the_turn_on_a_refusal(stage: dict[str, Any], sends: int) -> None:
    api = FakeApi(**stage)
    chat = Script(tool_call("send_message", {"text": "x"}), tool_call("send_message", {"text": "y"}, "two"))
    deliver = start(api, chat)
    deliver(MATCHED)
    assert deliver(FOLLOW_UP) == 204
    assert len(api.sends()) == sends


def test_leaves_other_conversations_other_rules_and_grants_redeemed_already() -> None:
    api, chat = FakeApi(redeem_status=409), Script()
    deliver = start(api, chat, automation_ids=["aut_another"])
    assert deliver(FOLLOW_UP) == 204
    assert deliver(MATCHED) == 204
    assert api.requests == []
    again = start(api, chat)
    assert again(MATCHED) == 204
    assert api.lines() == [f"POST /v1/automation-runs/{RUN}/reply-tokens"]
    assert chat.seen == []


def test_refuses_a_delivery_that_does_not_verify_and_calls_nothing() -> None:
    api = FakeApi()
    assert start(api, Script())(MATCHED, "whsec_wrong") == 400
    assert api.requests == []


def test_simulates_the_comment_and_the_reply_of_the_same_person() -> None:
    api = FakeApi()
    opus = api.client(BACKEND_KEY)
    assert ACCOUNT in simulate(opus, "comment", "Үнэ хэд вэ?")
    simulate(opus, "reply", "Thanks!")
    assert api.lines() == [
        "GET /v1/accounts?provider=instagram_login",
        "POST /v1/test_helpers/comments",
        "GET /v1/accounts?provider=instagram_login",
        "POST /v1/test_helpers/messages",
    ]
    assert api.body(1) == {"account_id": ACCOUNT, "from": "100000077", "name": "bold.mn", "text": "Үнэ хэд вэ?"}


def test_chat_completions_passes_the_tools_and_returns_the_tool_calls() -> None:
    seen: list[Any] = []

    def llm(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        call = {"id": "c1", "type": "function", "function": {"name": "send_message", "arguments": "{}"}}
        return httpx.Response(200, json={"choices": [{"message": {"content": None, "tool_calls": [call]}}]})

    http = httpx.Client(transport=httpx.MockTransport(llm))
    chat = chat_completions(base_url="https://llm.test/v1", api_key="sk-test", model="m", http_client=http)
    tool: ChatTool = {"type": "function", "function": {"name": "send_message", "description": "d", "parameters": {}}}
    answer = chat([{"role": "user", "content": "Hi"}], [tool])
    assert answer["tool_calls"][0]["function"]["name"] == "send_message"
    assert seen[0]["model"] == "m" and seen[0]["tools"] == [tool] and seen[0]["tool_choice"] == "auto"


def test_chat_completions_raises_after_its_attempts_fail() -> None:
    attempts: list[int] = []

    def down(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(503)

    http = httpx.Client(transport=httpx.MockTransport(down))
    chat = chat_completions(base_url="https://llm.test", api_key="k", model="m", backoff=0, http_client=http)
    with pytest.raises(RuntimeError, match="the model is unavailable"):
        chat([], [])
    assert len(attempts) == 3
