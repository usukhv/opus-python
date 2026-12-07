"""The FastAPI app: `POST /hooks/opus` receives Opus webhooks, redeems rule grants and runs the agent.

Run with `uv run uvicorn app.main:app --port 3000`. Needs OPUS_API_KEY (an opus_test_ key to start; it redeems the
reply token grants, so it needs inbox:read and inbox:send), OPUS_WEBHOOK_SECRET (the whsec_ of the endpoint) and the
model: LLM_API_KEY, LLM_MODEL and LLM_BASE_URL (an OpenAI-compatible API with tool calling). AUTOMATION_ID limits
the agent to the runs of one rule (several separated by commas); BOT_DISCLOSURE is put before the agent's first
message when the rule's DM went without the disclosure.
"""

# No `from __future__ import annotations`: FastAPI reads the route's annotations at runtime, and the dependency
# is a local of create_app.
import os
from collections.abc import Collection
from typing import Annotated

from fastapi import Depends, FastAPI
from opus import Event, Opus
from opus.fastapi import webhook_event
from opus.webhooks import WebhookSecret

from .chat import ChatFn, chat_completions
from .handler import ClientFor, Handler
from .sessions import Sessions


def chat_from_env() -> ChatFn:
    """The OpenAI-compatible model the environment names; fails at once when it names none."""
    missing = [name for name in ("LLM_API_KEY", "LLM_MODEL") if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"{', '.join(missing)} not set; see README.md")
    return chat_completions(
        base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1"),
        api_key=os.environ["LLM_API_KEY"],
        model=os.environ["LLM_MODEL"],
    )


def create_app(
    opus: Opus | None = None,
    chat: ChatFn | None = None,
    webhook_secret: WebhookSecret | None = None,
    sessions: Sessions | None = None,
    automation_ids: Collection[str] | None = None,
    disclosure: str | None = None,
    client_for: ClientFor | None = None,
) -> FastAPI:
    """The app. `opus` and `chat` default to ones from the environment, made on the first delivery."""
    app = FastAPI(title="Opus comment-to-DM starter")
    verified_event = webhook_event(webhook_secret)  # 400 when a delivery does not verify; the route does not run
    handlers: list[Handler] = []

    def handler() -> Handler:
        if not handlers:
            ids = automation_ids
            if ids is None:
                ids = [i for i in os.environ.get("AUTOMATION_ID", "").split(",") if i]
            handlers.append(
                Handler(
                    opus=opus if opus is not None else Opus(),
                    chat=chat if chat is not None else chat_from_env(),
                    sessions=sessions if sessions is not None else Sessions(),
                    automation_ids=ids,
                    disclosure=disclosure if disclosure is not None else os.environ.get("BOT_DISCLOSURE") or None,
                    client_for=client_for,
                )
            )
        return handlers[0]

    @app.get("/")
    def index() -> dict[str, object]:
        return {"ok": True, "webhook": "POST /hooks/opus"}

    # A plain def runs in FastAPI's thread pool, where the sync client and the model may block. An exception becomes
    # a 500 and Opus retries the delivery.
    @app.post("/hooks/opus", status_code=204)
    def opus_hook(event: Annotated[Event, Depends(verified_event)]) -> None:
        outcome = handler().handle(event)
        print(f"{event.id} {event.type}: {outcome.action} ({outcome.detail})")

    return app


app = create_app()
