"""A FastAPI dependency that verifies an Opus webhook and hands the route the typed event.

    from typing import Annotated
    from fastapi import Depends, FastAPI
    from opus import Event
    from opus.fastapi import webhook_event

    app = FastAPI()

    @app.post("/hooks/opus", status_code=204)
    async def opus_hook(event: Annotated[Event, Depends(webhook_event())]) -> None:
        ...

Needs FastAPI, which the SDK does not depend on: install it yourself or with `opus-sdk[fastapi]`. Nothing else in
the SDK imports this module.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import HTTPException, Request

from ._base import env_webhook_secrets
from ._events import Event
from .errors import OpusError, WebhookVerificationError
from .webhooks import DEFAULT_TOLERANCE_SECONDS, WebhookSecret, secret_list, unwrap_webhook

logger = logging.getLogger("opus.webhooks")

MAX_WEBHOOK_BODY_BYTES = 5 * 1024 * 1024
"""Bodies larger than this are refused with 413 before anything is verified. An Opus event is far smaller."""


def _declares_too_large(content_length: str | None, limit: int) -> bool:
    """True when a Content-Length header announces more than the cap; a missing or malformed one decides nothing."""
    text = (content_length or "").strip()
    return text.isascii() and text.isdigit() and int(text) > limit


async def _read_capped(request: Request, limit: int) -> bytes:
    """Reads the raw body with a running byte count and stops once it passes the cap."""
    if _declares_too_large(request.headers.get("content-length"), limit):
        raise HTTPException(status_code=413, detail="body too large")
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise HTTPException(status_code=413, detail="body too large")
        chunks.append(chunk)
    return b"".join(chunks)


def webhook_event(
    secret: WebhookSecret | None = None,
    *,
    tolerance_seconds: float = DEFAULT_TOLERANCE_SECONDS,
    max_body_bytes: int = MAX_WEBHOOK_BODY_BYTES,
) -> Callable[[Request], Coroutine[Any, Any, Event]]:
    """A dependency that reads the raw body, verifies the signature and returns the event as its model.

    secret: the endpoint's secret, or several while a rotated secret overlaps. Defaults to OPUS_WEBHOOK_SECRET
        (several separated by commas), read on each request.
    tolerance_seconds: largest accepted age of the signature. Default 300.
    max_body_bytes: a larger body answers 413 before it is verified. Default 5 MB.

    A request that does not verify answers 400 and the route does not run. The dependency reads the request
    stream itself, so the route must not also declare a body parameter.
    """

    async def dependency(request: Request) -> Event:
        secrets = secret_list(secret) if secret is not None else env_webhook_secrets()
        if not secrets:
            raise OpusError("No webhook secret: pass `secret` or set OPUS_WEBHOOK_SECRET.")
        body = await _read_capped(request, max_body_bytes)
        try:
            return unwrap_webhook(body, request.headers, secrets, tolerance_seconds=tolerance_seconds)
        except WebhookVerificationError as error:
            logger.warning("rejected an Opus webhook: %s", error.message)
            raise HTTPException(status_code=400, detail=error.message) from error

    return dependency
