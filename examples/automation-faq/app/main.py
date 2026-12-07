"""The FastAPI app: `POST /hooks/opus` receives Opus webhooks and answers from the FAQ.

Run with `uv run uvicorn app.main:app --port 3000`. Needs OPUS_API_KEY (an opus_test_ key to start) and
OPUS_WEBHOOK_SECRET (the whsec_ of the endpoint). Optional: FAQ_PATH (the FAQ file, app/data/faq.json by default),
EMBEDDING_PROVIDER (hashing by default, or openai with EMBEDDING_BASE_URL, EMBEDDING_API_KEY, EMBEDDING_MODEL),
FAQ_THRESHOLD, FAQ_MARGIN, FAQ_SMS_MAX_SEGMENTS, and OPUS_BASE_URL (the staging API by default).
"""

# No `from __future__ import annotations`: FastAPI reads the route's annotations at runtime, and the dependency
# is a local of create_app.
import os
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI
from opus import Event, Opus
from opus.fastapi import webhook_event
from opus.webhooks import WebhookSecret

from .embeddings import embedder_from_env
from .faq import Settings, handle_event
from .store import DEFAULT_FAQ, VectorStore, load_faq


def store_from_env() -> VectorStore:
    """The FAQ file the environment names, embedded with the environment's embedder."""
    return VectorStore(load_faq(Path(os.environ.get("FAQ_PATH", str(DEFAULT_FAQ)))), embedder_from_env())


def create_app(
    opus: Opus | None = None,
    store: VectorStore | None = None,
    webhook_secret: WebhookSecret | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    """The app. `opus` defaults to a client from the environment, made on the first delivery; `store` and
    `settings` to the environment's, made now, so a bad FAQ file or embedding setting fails at startup."""
    app = FastAPI(title="Opus FAQ starter")
    clients: list[Opus] = [opus] if opus is not None else []
    faq = store if store is not None else store_from_env()
    chosen = settings or Settings.from_env()
    verified_event = webhook_event(webhook_secret)  # 400 when a delivery does not verify; the route does not run

    def client() -> Opus:
        if not clients:
            clients.append(Opus())
        return clients[0]

    @app.get("/")
    def index() -> dict[str, object]:
        return {
            "ok": True,
            "webhook": "POST /hooks/opus",
            "entries": len(faq.entries),
            "embedder": faq.embedder.name,
            "threshold": chosen.threshold,
        }

    # A plain def runs in FastAPI's thread pool, where the sync client may block. An exception becomes a 500 and
    # Opus retries the delivery.
    @app.post("/hooks/opus", status_code=204)
    def opus_hook(event: Annotated[Event, Depends(verified_event)]) -> None:
        outcome = handle_event(client(), event, faq, chosen)
        print(f"{event.id} {event.type}: {outcome.action} ({outcome.detail})")

    return app


app = create_app()
