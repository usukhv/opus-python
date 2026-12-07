from __future__ import annotations

import hashlib
import hmac
import json

import httpx
import pytest

from opus import OpusError, WebhookVerificationError, unwrap_webhook, verify_webhook
from opus import types as t
from opus.types import Me

from .helpers import client, json_response, mock_api, sample

# The vector of services/api/internal/webhook/sign_test.go (TestSign_KnownVector): HMAC-SHA256 under the secret
# of "<t>.<body>", hex. The same literal is in the TypeScript SDK's tests.
GO_SECRET = "whsec_test"
GO_TIMESTAMP = 1700000000
GO_BODY = '{"a":1}'
GO_HEADER = "t=1700000000,v1=38877139021993b830af32feea6e18a8da83eb2f6e49ee50bd9e4cf4ca4d3789"

# A delivery with a UTF-8 (Cyrillic) body, signed with `openssl dgst -sha256 -hmac` over the same bytes.
SECRET = "whsec_Zk3mQ9pL2xV7nB4cR8tY1wE6"
TIMESTAMP = 1731484800
BODY = (
    '{"id":"6f1f8b1e-2f0b-4d0e-9a51-0c9f6f7c2a11","type":"message.received",'
    '"created_at":"2026-11-13T08:00:00Z","workspace_id":null,"data":{"text":"Сайн байна уу"}}'
)
HEADER = "t=1731484800,v1=4ad08296ca60ffbc2a0d0e70aa567c084f7a007e7887c285b56c4fdb0ed06597"


# An event as the API sends it now, signed below with `sign`.
PING = json.dumps(
    {
        "id": "evt_hny6ppjf7s6js6rt1yf8tz3bb8",
        "object": "event",
        "type": "test.ping",
        "created_at": "2026-11-13T08:00:00Z",
        "api_version": "2026-12-01",
        "livemode": True,
        "workspace_id": None,
        "data": {"object": {"object": "ping", "message": "Сайн байна уу", "livemode": True}},
    },
    ensure_ascii=False,
)


def sign(secret: str, timestamp: int, body: str) -> str:
    """Signs like webhook.Sign in Go."""
    mac = hmac.new(secret.encode(), f"{timestamp}.".encode() + body.encode(), hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={mac}"


def test_verify_accepts_the_go_known_vector() -> None:
    assert sign(GO_SECRET, GO_TIMESTAMP, GO_BODY) == GO_HEADER
    verify_webhook(GO_BODY, {"Opus-Signature": GO_HEADER}, GO_SECRET, now=GO_TIMESTAMP)


def test_unwrap_reads_a_utf8_event_from_text_or_bytes() -> None:
    headers = httpx.Headers({"opus-signature": sign(SECRET, TIMESTAMP, PING), "opus-event-type": "test.ping"})
    raw = PING.encode("utf-8")
    for body in (PING, raw, bytearray(raw), memoryview(raw)):
        event = unwrap_webhook(body, headers, SECRET, now=TIMESTAMP)
        assert isinstance(event, t.TestPingEvent)
        assert event.id == "evt_hny6ppjf7s6js6rt1yf8tz3bb8"
        assert event.workspace_id is None
        assert event.data.object.message == "Сайн байна уу"


def test_verify_reads_headers_in_any_case_and_list_values() -> None:
    headers = {"OPUS-SIGNATURE": [HEADER], "content-type": "application/json"}
    verify_webhook(BODY, headers, SECRET, now=TIMESTAMP)


def test_verify_rejects_wrong_secret_changed_body_and_reserialised_body() -> None:
    headers = {"opus-signature": HEADER}
    with pytest.raises(WebhookVerificationError, match="No signature matches"):
        verify_webhook(BODY, headers, "whsec_other", now=TIMESTAMP)
    with pytest.raises(WebhookVerificationError):
        verify_webhook(BODY.replace("уу", "уу!"), headers, SECRET, now=TIMESTAMP)
    with pytest.raises(WebhookVerificationError):
        verify_webhook(json.dumps(json.loads(BODY)), headers, SECRET, now=TIMESTAMP)


def test_verify_rejects_a_parsed_object_and_an_empty_secret() -> None:
    headers = {"opus-signature": HEADER}
    with pytest.raises(WebhookVerificationError, match="raw request body"):
        verify_webhook(json.loads(BODY), headers, SECRET, now=TIMESTAMP)
    with pytest.raises(WebhookVerificationError, match="secret"):
        verify_webhook(BODY, headers, "", now=TIMESTAMP)


def test_verify_enforces_the_tolerance_in_both_directions() -> None:
    headers = {"opus-signature": HEADER}
    verify_webhook(BODY, headers, SECRET, now=TIMESTAMP + 300)
    verify_webhook(BODY, headers, SECRET, now=TIMESTAMP - 300)
    with pytest.raises(WebhookVerificationError, match="300 seconds"):
        verify_webhook(BODY, headers, SECRET, now=TIMESTAMP + 301)
    with pytest.raises(WebhookVerificationError):
        verify_webhook(BODY, headers, SECRET, now=TIMESTAMP - 301)
    verify_webhook(BODY, headers, SECRET, now=TIMESTAMP + 900, tolerance_seconds=1000)
    with pytest.raises(WebhookVerificationError):
        verify_webhook(BODY, headers, SECRET)


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"opus-signature": None},
        {"opus-signature": ""},
        {"opus-signature": "v1=" + "a" * 64},
        {"opus-signature": f"t={TIMESTAMP}"},
        {"opus-signature": f"t={TIMESTAMP},v1=abc"},
        {"opus-signature": f"t=soon,v1={'a' * 64}"},
        {"opus-signature": f"t={TIMESTAMP},v1={'A' * 64}"},
    ],
)
def test_verify_rejects_missing_and_malformed_signature_headers(headers: dict[str, str | None]) -> None:
    with pytest.raises(WebhookVerificationError):
        verify_webhook(BODY, headers, SECRET, now=TIMESTAMP)


def test_verify_accepts_any_matching_v1_among_several() -> None:
    good = HEADER.split("v1=")[1]
    header = f"t={TIMESTAMP},v1={'0' * 64}, v1={good}"
    verify_webhook(BODY, {"opus-signature": header}, SECRET, now=TIMESTAMP)


def test_verify_matches_reference_signatures_for_many_bodies_and_secrets() -> None:
    for index in range(25):
        secret = f"whsec_{index}_{'s' * index}"
        body = json.dumps({"n": index, "text": "мэдээ " * index}, ensure_ascii=False)
        header = sign(secret, TIMESTAMP + index, body)
        verify_webhook(body, {"opus-signature": header}, secret, now=TIMESTAMP + index)
        with pytest.raises(WebhookVerificationError):
            verify_webhook(body + " ", {"opus-signature": header}, secret, now=TIMESTAMP + index)


def test_unwrap_rejects_a_signed_body_that_is_not_an_event() -> None:
    for body in ("not json", '{"id": 1}'):
        header = sign(SECRET, TIMESTAMP, body)
        with pytest.raises(WebhookVerificationError, match="The webhook body is not"):
            unwrap_webhook(body, {"opus-signature": header}, SECRET, now=TIMESTAMP)


def test_unwrap_is_reachable_from_the_client_with_a_default_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    api = mock_api(json_response(sample(Me)))
    headers = {"opus-signature": sign(SECRET, TIMESTAMP, PING)}
    with_secret = client(api, webhook_secret=SECRET)
    assert with_secret.webhooks.unwrap(PING, headers, now=TIMESTAMP).type == "test.ping"
    with_secret.webhooks.verify(PING, headers, now=TIMESTAMP)
    with pytest.raises(WebhookVerificationError):
        with_secret.webhooks.unwrap(PING, headers, "whsec_other", now=TIMESTAMP)

    without_secret = client(api)
    assert isinstance(without_secret.webhooks.unwrap(PING, headers, SECRET, now=TIMESTAMP), t.TestPingEvent)
    with pytest.raises(OpusError, match="No webhook secret"):
        without_secret.webhooks.unwrap(PING, headers, now=TIMESTAMP)

    monkeypatch.setenv("OPUS_WEBHOOK_SECRET", SECRET)
    assert client(api).webhooks.unwrap(PING, headers, now=TIMESTAMP).id.startswith("evt_")
    assert len(api.calls) == 0
