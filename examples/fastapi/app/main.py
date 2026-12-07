"""The FastAPI app: `POST /hooks/opus` receives Opus webhooks.

Run with `uv run uvicorn app.main:app --port 3000`. Needs OPUS_API_KEY (an opus_test_ key to start) and
OPUS_WEBHOOK_SECRET (the whsec_ of the endpoint); OPUS_BASE_URL is optional, the staging API by default.
"""

# No `from __future__ import annotations`: FastAPI reads the route's annotations at runtime, and the dependency
# is a local of create_app.
from typing import Annotated

from fastapi import Depends, FastAPI
from opus import Event, Opus
from opus.fastapi import webhook_event
from opus.webhooks import WebhookSecret

from .reply import answer


def create_app(opus: Opus | None = None, webhook_secret: WebhookSecret | None = None) -> FastAPI:
    """The app. `opus` defaults to a client from the environment, made on the first delivery."""
    app = FastAPI(title="Opus webhook starter")
    clients: list[Opus] = [opus] if opus is not None else []
    verified_event = webhook_event(webhook_secret)  # 400 when a delivery does not verify; the route does not run

    def client() -> Opus:
        if not clients:
            clients.append(Opus())
        return clients[0]

    @app.get("/")
    def index() -> dict[str, object]:
        return {"ok": True, "webhook": "POST /hooks/opus"}

    # A plain def runs in FastAPI's thread pool, where the sync client may block. An exception becomes a 500 and
    # Opus retries the delivery.
    @app.post("/hooks/opus", status_code=204)
    def opus_hook(event: Annotated[Event, Depends(verified_event)]) -> None:
        answer(client(), event)

    return app


app = create_app()
