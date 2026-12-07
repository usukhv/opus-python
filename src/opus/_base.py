"""What the sync and async clients share: configuration, request building and response parsing. No I/O."""

from __future__ import annotations

import json
import os
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal, TypeVar
from urllib.parse import quote

import httpx
from pydantic import ValidationError
from typing_extensions import TypedDict

from ._generated.operations import OPERATIONS, OperationId
from ._models import OpusModel
from ._response import APIResponse, describe_response
from ._version import API_VERSION, SDK_VERSION
from .errors import OpusError

ENVIRONMENTS: dict[str, str] = {
    "production": "https://api.opus.mn/v1",
}
Environment = Literal["production"]

DEFAULT_TIMEOUT = 60.0
"""Seconds per attempt."""
DEFAULT_MAX_RETRIES = 2

HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
Query = Mapping[str, object]

ModelT = TypeVar("ModelT", bound=OpusModel)


class RequestOptions(TypedDict, total=False):
    """Options of a single call; each overrides the client's setting for that call only."""

    timeout: float
    """Seconds per attempt before the request is abandoned (and retried)."""
    max_retries: int
    idempotency_key: str
    """Your own Idempotency-Key; by default the SDK makes one per call and reuses it on every retry."""
    headers: Mapping[str, str]


@dataclass(frozen=True)
class ClientConfig:
    api_key: str
    base_url: str
    api_version: str
    timeout: float
    max_retries: int
    default_headers: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class APIRequest:
    method: str
    path: str
    """Path under the base URL, starting with a slash."""
    query: Query | None = None
    body: object = None
    idempotency_key: bool = False
    """True when the operation honours Idempotency-Key, so the SDK sends one and may retry the write."""
    options: RequestOptions | None = None


@dataclass(frozen=True)
class PreparedRequest:
    """A request ready to be sent, the same on every attempt."""

    method: str
    url: str
    params: httpx.QueryParams
    headers: dict[str, str]
    content: bytes | None
    timeout: float
    max_retries: int
    safe: bool
    """Repeating the request cannot run the operation twice."""


def read_env(name: str) -> str | None:
    return os.environ.get(name, "").strip() or None


def env_webhook_secrets() -> tuple[str, ...]:
    """The webhook secrets of OPUS_WEBHOOK_SECRET: one, or several separated by commas (a rotation's overlap)."""
    parts = (part.strip() for part in (read_env("OPUS_WEBHOOK_SECRET") or "").split(","))
    return tuple(part for part in parts if part)


def _non_negative(name: str, value: float | None, fallback: float) -> float:
    if value is None:
        return fallback
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value < float("inf"):
        raise OpusError(f"{name} must be a number of 0 or more.")
    return value


def _resolve_base_url(base_url: str | None, environment: str | None) -> str:
    if base_url:
        return base_url
    if environment:
        if environment not in ENVIRONMENTS:
            raise OpusError(f'Unknown environment "{environment}": use production or next.')
        return ENVIRONMENTS[environment]
    return read_env("OPUS_BASE_URL") or ENVIRONMENTS["production"]


def resolve_config(
    *,
    api_key: str | None,
    base_url: str | None,
    environment: str | None,
    version: str | None,
    timeout: float | None,
    max_retries: int | None,
    default_headers: Mapping[str, str] | None,
) -> ClientConfig:
    key = api_key or read_env("OPUS_API_KEY")
    if not key:
        raise OpusError("No API key: pass api_key or set OPUS_API_KEY. Create keys at app.opus.mn.")
    return ClientConfig(
        api_key=key,
        base_url=_resolve_base_url(base_url, environment),
        api_version=version or API_VERSION,
        timeout=_non_negative("timeout", timeout, DEFAULT_TIMEOUT),
        max_retries=int(_non_negative("max_retries", max_retries, DEFAULT_MAX_RETRIES)),
        default_headers=dict(default_headers or {}),
    )


def _query_text(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def build_query(query: Query | None) -> httpx.QueryParams:
    pairs: list[tuple[str, str | int | float | bool | None]] = []
    for name, value in (query or {}).items():
        if value is None:
            continue
        values = value if isinstance(value, (list, tuple)) else [value]
        pairs.extend((name, _query_text(item)) for item in values)
    return httpx.QueryParams(pairs)


def fill_path(template: str, params: Mapping[str, str] | None = None) -> str:
    """Fills the `{name}` placeholders of an operation's path."""
    parts = []
    for part in template.split("/"):
        if part.startswith("{") and part.endswith("}"):
            value = (params or {}).get(part[1:-1])
            if not isinstance(value, str) or value == "":
                raise ValueError(f"A non-empty {part[1:-1]} is required.")
            if value.strip(".") == "":
                # A dot segment would be resolved by the HTTP client and reach another path.
                raise ValueError(f"{part[1:-1]} cannot be a dot segment.")
            part = quote(value, safe="")
        parts.append(part)
    return "/".join(parts)


def operation_request(
    operation_id: OperationId,
    *,
    path: Mapping[str, str] | None = None,
    query: Query | None = None,
    body: object = None,
    options: RequestOptions | None = None,
) -> APIRequest:
    """The request of a generated operation: method, path and idempotency come from the operation map."""
    op = OPERATIONS[operation_id]
    return APIRequest(
        method=op.method,
        path=fill_path(op.path, path),
        query=query,
        body=body,
        idempotency_key=op.idempotency_key,
        options=options,
    )


def prepare(config: ClientConfig, req: APIRequest) -> PreparedRequest:
    options = req.options or {}
    idempotency_key = options.get("idempotency_key") or (uuid.uuid4().hex if req.idempotency_key else None)
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {config.api_key}",
        "Opus-Version": config.api_version,
        "Opus-Client": f"opus-sdk-python/{SDK_VERSION}",
        **config.default_headers,
    }
    content: bytes | None = None
    if req.body is not None:
        headers["Content-Type"] = "application/json"
        content = json.dumps(req.body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if idempotency_key is not None:
        headers["Idempotency-Key"] = idempotency_key
    headers.update(options.get("headers") or {})
    return PreparedRequest(
        method=req.method,
        url=config.base_url.rstrip("/") + req.path,
        params=build_query(req.query),
        headers=headers,
        content=content,
        timeout=_non_negative("timeout", options.get("timeout"), config.timeout),
        max_retries=int(_non_negative("max_retries", options.get("max_retries"), config.max_retries)),
        safe=req.method == "GET" or (req.idempotency_key and idempotency_key is not None),
    )


def parse_body(response: httpx.Response) -> Any:
    if response.content == b"":
        return None
    try:
        return json.loads(response.content)
    except ValueError as cause:
        raise OpusError(
            f"The API answered {response.status_code} with a body that is not JSON.",
            status=response.status_code,
            request_id=response.headers.get("x-request-id"),
            headers=response.headers,
        ) from cause


def _mismatch(response: httpx.Response, cause: ValidationError) -> OpusError:
    first = cause.errors(include_url=False, include_input=False)[0]
    where = ".".join(str(part) for part in first["loc"])
    return OpusError(
        f"The API answered {response.status_code} with a body this SDK version does not understand "
        f"({cause.error_count()} problems, first at `{where}`: {first['msg']}). "
        "Upgrade the SDK, or read the raw body with request().",
        status=response.status_code,
        request_id=response.headers.get("x-request-id"),
        headers=response.headers,
    )


def build_model(parse: Callable[[object], ModelT], data: object, response: httpx.Response) -> ModelT:
    """Parses `data` into a model (`Model.model_validate`, or a function that picks the model) and attaches
    what the response's headers say."""
    try:
        model = parse(data)
    except ValidationError as cause:
        raise _mismatch(response, cause) from cause
    model._api_response = describe_response(response)
    return model


def build_items(
    parse: Callable[[object], ModelT], body: object, response: httpx.Response
) -> tuple[list[ModelT], APIResponse]:
    """The items of a list envelope as models."""
    raw = body.get("data") if isinstance(body, dict) else None
    try:
        items = [parse(item) for item in raw] if isinstance(raw, list) else []
    except ValidationError as cause:
        raise _mismatch(response, cause) from cause
    return items, describe_response(response)
