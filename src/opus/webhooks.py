"""Webhook signature verification. Needs no API key: a receiver can use these functions on their own.

Opus signs every delivery twice, and either signature is enough:

- `Opus-Signature: t=<unix seconds>,v1=<hex>`, an HMAC-SHA256 under the endpoint's secret (`whsec_...`) of
  `<t>.<raw body>`;
- Standard Webhooks (standardwebhooks.com): `webhook-id`, `webhook-timestamp` and
  `webhook-signature: v1,<base64>`, an HMAC-SHA256 of `<id>.<timestamp>.<raw body>` under the base64 decoding
  of the secret after `whsec_`.

While a rotated secret overlaps with its successor, each header carries one signature per secret.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import re
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import TypeAlias

from pydantic import ValidationError

from ._events import Event, parse_event
from .errors import OpusError, WebhookVerificationError

RawBody: TypeAlias = str | bytes | bytearray | memoryview
"""The raw request body, exactly as received. A parsed and re-serialised body does not verify."""

HeadersInput: TypeAlias = Mapping[str, str | Sequence[str] | None]
"""Request headers: any mapping (httpx, Starlette, Django, Flask, a plain dict), names in any case."""

WebhookSecret: TypeAlias = str | Sequence[str]
"""The endpoint's signing secret (`whsec_...`), or several.

After `webhooks.endpoints.rotate_secret` pass the new and the replaced secret until the overlap ends: a delivery
signed with either one verifies.
"""

DEFAULT_TOLERANCE_SECONDS = 300

_SECRET_MARKER = "whsec_"
_NO_MATCH = "No signature matches; check the endpoint secret and that the body is the raw one."


def header_value(headers: HeadersInput, name: str) -> str | None:
    """Reads one header, ignoring case; the first value when there are several."""
    wanted = name.lower()
    for key, value in headers.items():
        if str(key).lower() != wanted or value is None:
            continue
        if isinstance(value, str):
            return value
        return value[0] if len(value) > 0 else None
    return None


@dataclass(frozen=True)
class SignedRequest:
    """What a signature scheme needs to check one request."""

    body: bytes
    headers: HeadersInput
    secrets: tuple[str, ...]
    """At least one; the request verifies when a signature matches any of them."""
    tolerance_seconds: float
    now_seconds: float


@dataclass(frozen=True)
class SignatureScheme:
    """A way Opus signs webhooks.

    Opus sends both schemes on every delivery; `verify_webhook` accepts the request when any scheme whose
    headers it carries verifies.
    """

    name: str
    applies_to: Callable[[HeadersInput], bool]
    verify: Callable[[SignedRequest], None]


def _to_bytes(body: object) -> bytes:
    if isinstance(body, str):
        return body.encode("utf-8")
    if isinstance(body, (bytes, bytearray, memoryview)):
        return bytes(body)
    raise WebhookVerificationError(
        "Pass the raw request body (a string or bytes), not a parsed object; parsing changes the bytes."
    )


def _check_timestamp(timestamp: str, request: SignedRequest) -> None:
    if abs(request.now_seconds - int(timestamp)) > request.tolerance_seconds:
        raise WebhookVerificationError(
            f"The signature timestamp is more than {request.tolerance_seconds:g} seconds from now; "
            "the request may be replayed."
        )


def _any_match(expected: Iterable[bytes], given: Sequence[bytes]) -> bool:
    """True when a given signature equals an expected one.

    Each comparison takes constant time and every pair is compared, so the time taken does not tell which one
    matched.
    """
    valid = False
    for want in expected:
        for signature in given:
            if hmac.compare_digest(want, signature):
                valid = True
    return valid


def _parse_opus_signature(header: str) -> tuple[str, list[str]]:
    """Parses `t=<unix seconds>,v1=<hex>`; several v1 values are accepted, any one may match."""
    timestamp: str | None = None
    signatures: list[str] = []
    for part in header.split(","):
        key, _, value = part.strip().partition("=")
        if key == "t" and re.fullmatch(r"[0-9]+", value):
            timestamp = value
        elif key == "v1" and re.fullmatch(r"[0-9a-f]{64}", value):
            signatures.append(value)
    if timestamp is None or not signatures:
        raise WebhookVerificationError("The Opus-Signature header is malformed.")
    return timestamp, signatures


def _verify_opus_signature(request: SignedRequest) -> None:
    timestamp, signatures = _parse_opus_signature(header_value(request.headers, "opus-signature") or "")
    _check_timestamp(timestamp, request)
    signed = timestamp.encode("ascii") + b"." + request.body
    expected = (
        hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest().encode("ascii")
        for secret in request.secrets
    )
    if not _any_match(expected, [signature.encode("ascii") for signature in signatures]):
        raise WebhookVerificationError(_NO_MATCH)


def _standard_key(secret: str) -> bytes:
    """The signing key of the Standard Webhooks specification: the base64 decoding of the secret after `whsec_`.

    A secret that is not base64 is used as written, as the API does.
    """
    try:
        key = base64.b64decode(secret.removeprefix(_SECRET_MARKER), validate=True)
    except (binascii.Error, ValueError):
        return secret.encode("utf-8")
    return key or secret.encode("utf-8")


def _verify_standard_webhooks(request: SignedRequest) -> None:
    message_id = header_value(request.headers, "webhook-id") or ""
    timestamp = header_value(request.headers, "webhook-timestamp") or ""
    if message_id == "":
        raise WebhookVerificationError("The request has a webhook-signature header but no webhook-id.")
    # Only the canonical form of the timestamp is accepted, as in the API.
    if not re.fullmatch(r"0|[1-9][0-9]*", timestamp):
        raise WebhookVerificationError("The webhook-timestamp header is missing or malformed.")
    _check_timestamp(timestamp, request)
    header = header_value(request.headers, "webhook-signature") or ""
    # A signature of another version is not ours to check.
    given = [part.encode("utf-8") for part in header.split() if part.startswith("v1,")]
    if not given:
        raise WebhookVerificationError("The webhook-signature header is malformed.")
    signed = f"{message_id}.{timestamp}.".encode() + request.body
    expected = (
        b"v1," + base64.b64encode(hmac.new(_standard_key(secret), signed, hashlib.sha256).digest())
        for secret in request.secrets
    )
    if not _any_match(expected, given):
        raise WebhookVerificationError(_NO_MATCH)


opus_signature_scheme = SignatureScheme(
    name="opus-signature",
    applies_to=lambda headers: header_value(headers, "opus-signature") is not None,
    verify=_verify_opus_signature,
)

standard_webhooks_scheme = SignatureScheme(
    name="standard-webhooks",
    applies_to=lambda headers: header_value(headers, "webhook-signature") is not None,
    verify=_verify_standard_webhooks,
)

signature_schemes: tuple[SignatureScheme, ...] = (opus_signature_scheme, standard_webhooks_scheme)


def secret_list(secret: object) -> tuple[str, ...]:
    """The secrets of a `WebhookSecret`, without empty ones."""
    values = [secret] if isinstance(secret, str) else list(secret) if isinstance(secret, Sequence) else []
    return tuple(value for value in values if isinstance(value, str) and value != "")


def verify_webhook(
    raw_body: RawBody,
    headers: HeadersInput,
    secret: WebhookSecret,
    *,
    tolerance_seconds: float = DEFAULT_TOLERANCE_SECONDS,
    now: float | None = None,
) -> None:
    """Raises `WebhookVerificationError` unless the request is signed by Opus with `secret` and recent enough.

    `secret` is one secret or several (a rotation's new and replaced secret). Either signature scheme is enough:
    `Opus-Signature`, or the Standard Webhooks headers. `now` is the current time in unix seconds, for tests.
    """
    secrets = secret_list(secret)
    if not secrets:
        raise WebhookVerificationError("A webhook secret (whsec_...) is required.")
    schemes = [scheme for scheme in signature_schemes if scheme.applies_to(headers)]
    if not schemes:
        raise WebhookVerificationError("The request has no Opus-Signature or webhook-signature header.")
    request = SignedRequest(
        body=_to_bytes(raw_body),
        headers=headers,
        secrets=secrets,
        tolerance_seconds=tolerance_seconds,
        now_seconds=float(int(time.time() if now is None else now)),
    )
    first_error: WebhookVerificationError | None = None
    for scheme in schemes:
        try:
            scheme.verify(request)
            return
        except WebhookVerificationError as error:
            first_error = first_error or error
    assert first_error is not None
    raise first_error


def unwrap_webhook(
    raw_body: RawBody,
    headers: HeadersInput,
    secret: WebhookSecret,
    *,
    tolerance_seconds: float = DEFAULT_TOLERANCE_SECONDS,
    now: float | None = None,
) -> Event:
    """Verifies the request like `verify_webhook`, then parses and returns the event as the model of its type.

    An event of a type this SDK version does not know comes back as `UnknownEvent`. A verified event of a known
    type that does not fit its model raises `OpusError` (not `WebhookVerificationError`): upgrade the SDK.
    """
    verify_webhook(raw_body, headers, secret, tolerance_seconds=tolerance_seconds, now=now)
    try:
        data = json.loads(_to_bytes(raw_body))
    except ValueError as cause:
        raise WebhookVerificationError("The webhook body is not JSON.") from cause
    if not isinstance(data, dict) or not isinstance(data.get("id"), str) or not isinstance(data.get("type"), str):
        raise WebhookVerificationError("The webhook body is not an Opus event.")
    try:
        return parse_event(data)
    except ValidationError as cause:
        first = cause.errors(include_url=False, include_input=False)[0]
        where = ".".join(str(part) for part in first["loc"])
        raise OpusError(
            f"The `{data['type']}` event does not fit this SDK version's model "
            f"({cause.error_count()} problems, first at `{where}`: {first['msg']}). Upgrade the SDK."
        ) from cause
