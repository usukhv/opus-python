"""The FastAPI app: `POST /hooks/opus` receives Opus webhooks and runs the agent.

Run with `uv run uvicorn app.main:app --port 3000`. Needs OPUS_API_KEY (an opus_test_ key to start),
OPUS_WEBHOOK_SECRET (the whsec_ of the endpoint) and the model: LLM_API_KEY, LLM_MODEL and LLM_BASE_URL (an
OpenAI-compatible API). AGENT_MODE=suggest stores drafts instead of sending. OPUS_BASE_URL is optional, the staging
API by default.
"""

# No `from __future__ import annotations`: FastAPI reads the route's annotations at runtime, and the dependency
# is a local of create_app.
import os
from typing import Annotated, Literal

from fastapi import Depends, FastAPI
from opus import Event, Opus
from opus.fastapi import webhook_event
from opus.webhooks import WebhookSecret

from .agent import handle_event
from .model import ModelFn
from .openai_compatible import chat_completions_model


def model_from_env() -> ModelFn:
    """The OpenAI-compatible model the environment names; fails at once when it names none."""
    missing = [name for name in ("LLM_API_KEY", "LLM_MODEL") if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"{', '.join(missing)} not set; see README.md")
    return chat_completions_model(
        base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1"),
        api_key=os.environ["LLM_API_KEY"],
        model=os.environ["LLM_MODEL"],
    )


def create_app(
    opus: Opus | None = None,
    model: ModelFn | None = None,
    webhook_secret: WebhookSecret | None = None,
    mode: Literal["send", "suggest"] | None = None,
) -> FastAPI:
    """The app. `opus` and `model` default to ones from the environment, made on the first delivery."""
    app = FastAPI(title="Opus inbound agent starter")
    clients: list[Opus] = [opus] if opus is not None else []
    models: list[ModelFn] = [model] if model is not None else []
    verified_event = webhook_event(webhook_secret)  # 400 when a delivery does not verify; the route does not run
    send_mode: Literal["send", "suggest"] = mode or ("suggest" if os.environ.get("AGENT_MODE") == "suggest" else "send")

    def client() -> Opus:
        if not clients:
            clients.append(Opus())
        return clients[0]

    def decide() -> ModelFn:
        if not models:
            models.append(model_from_env())
        return models[0]

    @app.get("/")
    def index() -> dict[str, object]:
        return {"ok": True, "webhook": "POST /hooks/opus", "mode": send_mode}

    # A plain def runs in FastAPI's thread pool, where the sync client and the model may block. An exception becomes
    # a 500 and Opus retries the delivery.
    @app.post("/hooks/opus", status_code=204)
    def opus_hook(event: Annotated[Event, Depends(verified_event)]) -> None:
        outcome = handle_event(client(), event, decide(), mode=send_mode)
        print(f"{event.id} {event.type}: {outcome.action} ({outcome.detail})")

    return app


app = create_app()
