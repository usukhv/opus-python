"""The webhook toolkit: both signature schemes, secret rotation, typed events and the event log's paging."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from opus import (
    EVENT_TYPES,
    Event,
    OpusError,
    UnknownEvent,
    WebhookVerificationError,
    parse_event,
    unwrap_webhook,
    verify_webhook,
)
from opus import types as t
from opus._generated.events import EVENT_MODELS
from opus.types import Conversation, Message, MessageReceivedEvent

from .helpers import async_client, client, json_response, mock_api, sample

# Shared with the TypeScript SDK; the cases are those of the Go tests in services/api/internal/webhook. The file is
# testdata/ of the public repository, or sdks/testdata/ of Opus's main repository.
_VECTOR_FILES = [Path(__file__).resolve().parents[n] / "testdata" / "webhook-vectors.json" for n in (1, 2)]
VECTORS: dict[str, Any] = json.loads(next(p for p in _VECTOR_FILES if p.exists()).read_text(encoding="utf-8"))

SECRET = "whsec_0123456789abcdefghijABCDEFGHIJ01"
OLD_SECRET = "whsec_abcdefghijABCDEFGHIJ0123456789ab"
NOW = 1794556800
EVENT_ID = "evt_hny6ppjf7s6js6rt1yf8tz3bb8"


def event_body(**overrides: Any) -> str:
    event = {
        "id": EVENT_ID,
        "object": "event",
        "type": "test.ping",
        "created_at": "2026-11-13T08:00:00Z",
        "api_version": "2026-12-01",
        "livemode": True,
        "workspace_id": None,
        "data": {"object": {"object": "ping", "message": "Сайн байна уу", "livemode": True}},
        **overrides,
    }
    return json.dumps(event, ensure_ascii=False)


PING = event_body()


def delivery_headers(body: str, secrets: list[str], timestamp: int = NOW, event_id: str = EVENT_ID) -> dict[str, str]:
    """Signs like job.sign in Go: both schemes, one signature per secret."""
    raw = body.encode("utf-8")
    opus = [hmac.new(s.encode(), f"{timestamp}.".encode() + raw, hashlib.sha256).hexdigest() for s in secrets]
    standard = [
        base64.b64encode(
            hmac.new(
                base64.b64decode(s.removeprefix("whsec_")), f"{event_id}.{timestamp}.".encode() + raw, hashlib.sha256
            ).digest()
        ).decode("ascii")
        for s in secrets
    ]
    return {
        "content-type": "application/json",
        "opus-signature": f"t={timestamp}," + ",".join(f"v1={mac}" for mac in opus),
        "webhook-id": event_id,
        "webhook-timestamp": str(timestamp),
        "webhook-signature": " ".join(f"v1,{mac}" for mac in standard),
    }


@pytest.mark.parametrize("vector", VECTORS["cases"], ids=lambda vector: vector["name"])
def test_signature_vector_of_the_api(vector: dict[str, Any]) -> None:
    for headers in (vector["headers"], httpx.Headers(vector["headers"])):

        def check(headers: Any = headers) -> None:
            verify_webhook(
                vector["body"],
                headers,
                vector["secrets"],
                now=vector["now"],
                tolerance_seconds=VECTORS["tolerance_seconds"],
            )

        if vector["valid"]:
            check()
        else:
            with pytest.raises(WebhookVerificationError):
                check()


def test_vectors_hold_both_outcomes_for_both_schemes() -> None:
    for prefix in ("opus:", "standard:"):
        outcomes = {case["valid"] for case in VECTORS["cases"] if case["name"].startswith(prefix)}
        assert outcomes == {True, False}


def test_rotation_accepts_either_secret_when_given_both() -> None:
    by_successor = delivery_headers(PING, [SECRET])
    by_both = delivery_headers(PING, [SECRET, OLD_SECRET])
    by_replaced = delivery_headers(PING, [OLD_SECRET])
    for headers in (by_successor, by_both, by_replaced):
        verify_webhook(PING, headers, [SECRET, OLD_SECRET], now=NOW)
        verify_webhook(PING, headers, (OLD_SECRET, SECRET), now=NOW)
    verify_webhook(PING, by_both, OLD_SECRET, now=NOW)
    with pytest.raises(WebhookVerificationError, match="No signature matches"):
        verify_webhook(PING, by_replaced, [SECRET], now=NOW)
    with pytest.raises(WebhookVerificationError, match="secret"):
        verify_webhook(PING, by_both, [], now=NOW)


def test_each_scheme_verifies_on_its_own() -> None:
    headers = delivery_headers(PING, [SECRET])
    standard_only = {name: value for name, value in headers.items() if name != "opus-signature"}
    verify_webhook(PING, standard_only, SECRET, now=NOW)
    verify_webhook(PING, {"Opus-Signature": headers["opus-signature"]}, SECRET, now=NOW)
    with pytest.raises(WebhookVerificationError, match="No signature matches"):
        verify_webhook(PING + " ", standard_only, SECRET, now=NOW)
    with pytest.raises(WebhookVerificationError, match="300 seconds"):
        verify_webhook(PING, standard_only, SECRET, now=NOW + 301)
    with pytest.raises(WebhookVerificationError, match="no Opus-Signature or webhook-signature"):
        verify_webhook(PING, {"content-type": "application/json"}, SECRET, now=NOW)


def test_client_takes_several_default_secrets_from_the_option_and_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = mock_api(json_response({}))
    headers = delivery_headers(PING, [OLD_SECRET])
    client(api, webhook_secret=[SECRET, OLD_SECRET]).webhooks.verify(PING, headers, now=NOW)
    with pytest.raises(WebhookVerificationError):
        client(api, webhook_secret=SECRET).webhooks.verify(PING, headers, now=NOW)

    monkeypatch.setenv("OPUS_WEBHOOK_SECRET", f"{SECRET}, {OLD_SECRET}")
    assert isinstance(async_client(api).webhooks.unwrap(PING, headers, now=NOW), t.TestPingEvent)
    assert len(api.calls) == 0


def test_unwrap_returns_the_model_of_the_event_type() -> None:
    message = sample(MessageReceivedEvent)
    assert message["type"] == "message.received"
    body = json.dumps(message)
    event: Event = unwrap_webhook(body, delivery_headers(body, [SECRET]), SECRET, now=NOW)
    assert isinstance(event, MessageReceivedEvent)
    assert isinstance(event.data.object, Message)
    assert isinstance(event.data.conversation, Conversation)

    ping = unwrap_webhook(PING, delivery_headers(PING, [SECRET]), SECRET, now=NOW)
    assert isinstance(ping, t.TestPingEvent)
    assert ping.data.object.message == "Сайн байна уу"
    assert ping.to_dict() == json.loads(PING)


def test_unwrap_accepts_an_event_type_it_does_not_know() -> None:
    body = event_body(type="conversation.blocked", data={"object": {"object": "conversation", "id": "conv_1"}})
    event = unwrap_webhook(body, delivery_headers(body, [SECRET]), SECRET, now=NOW)
    assert isinstance(event, UnknownEvent)
    assert event.type == "conversation.blocked"
    assert event.type not in EVENT_TYPES
    assert event.data["object"]["id"] == "conv_1"
    assert event.to_dict()["api_version"] == "2026-12-01"


def test_unwrap_keeps_members_added_to_a_known_event() -> None:
    body = event_body(livemode=True, data={"object": {"object": "ping", "message": "hi", "extra": 1}})
    event = unwrap_webhook(body, delivery_headers(body, [SECRET]), SECRET, now=NOW)
    assert isinstance(event, t.TestPingEvent)
    assert event.to_dict()["livemode"] is True
    assert event.data.object.to_dict()["extra"] == 1


def test_unwrap_tells_a_known_event_that_does_not_fit_from_a_bad_signature() -> None:
    body = event_body(data={"object": {"object": "ping"}})
    with pytest.raises(OpusError, match=r"`test.ping` event does not fit") as caught:
        unwrap_webhook(body, delivery_headers(body, [SECRET]), SECRET, now=NOW)
    assert not isinstance(caught.value, WebhookVerificationError)
    for not_an_event in ("[1]", '"text"', '{"type":"test.ping"}'):
        with pytest.raises(WebhookVerificationError, match="not an Opus event"):
            unwrap_webhook(not_an_event, delivery_headers(not_an_event, [SECRET]), SECRET, now=NOW)


def test_every_event_type_has_a_model_that_parses_its_own_sample() -> None:
    assert tuple(EVENT_MODELS) == EVENT_TYPES
    assert "message.received" in EVENT_TYPES
    for event_type, model in EVENT_MODELS.items():
        body = sample(model)
        assert body["type"] == event_type
        assert type(parse_event(body)) is model


def events_page(ids: list[str], has_more: bool, cursor: str) -> httpx.Response:
    data = [json.loads(event_body(id=event_id)) for event_id in ids]
    return json_response({"object": "list", "data": data, "has_more": has_more, "next_cursor": cursor})


def test_event_list_stops_at_the_last_page_although_it_carries_a_cursor() -> None:
    api = mock_api(events_page(["evt_1", "evt_2"], True, "cur_1"), events_page(["evt_3"], False, "cur_2"))
    page = client(api).events.list(type="test.ping")
    assert [event.id for event in page] == ["evt_1", "evt_2", "evt_3"]
    assert len(api.calls) == 2
    assert api.query(1) == {"type": "test.ping", "cursor": "cur_1"}

    last = page.next_page()
    assert last.has_more is False
    assert last.has_next_page() is False
    assert last.next_cursor == "cur_2"
    with pytest.raises(OpusError, match="last page"):
        last.next_page()


async def test_async_event_list_stops_at_the_last_page_and_types_each_item() -> None:
    unknown = json.loads(event_body(id="evt_2", type="conversation.blocked", data={"object": {"object": "x"}}))
    first = json_response(
        {"object": "list", "data": [json.loads(PING), unknown], "has_more": False, "next_cursor": "cur_1"}
    )
    api = mock_api(first)
    page = await async_client(api).events.list()
    assert [type(event) for event in page.data] == [t.TestPingEvent, UnknownEvent]
    assert [event.id async for event in page] == [EVENT_ID, "evt_2"]
    assert len(api.calls) == 1
    assert page.next_cursor == "cur_1"


def test_event_retrieve_returns_the_model_of_its_type_with_the_response() -> None:
    api = mock_api(json_response(json.loads(PING)))
    event = client(api).events.retrieve(EVENT_ID)
    assert isinstance(event, t.TestPingEvent)
    assert event.api_response is not None
    assert event.api_response.request_id is not None


def test_event_that_does_not_fit_its_model_is_an_sdk_mismatch() -> None:
    api = mock_api(json_response(json.loads(event_body(data={"object": {"object": "ping"}}))))
    with pytest.raises(OpusError, match="does not understand"):
        client(api).events.retrieve(EVENT_ID)
