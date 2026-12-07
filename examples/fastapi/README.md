# Opus starter: FastAPI

A FastAPI app that receives Opus webhooks, verifies their signature with the Python SDK's `webhook_event`
dependency and answers every incoming message in its conversation with the sync client. It runs against your test
mode, so no platform account is needed.

| File | What it does |
|---|---|
| `app/main.py` | `create_app()`: `POST /hooks/opus` with `Depends(webhook_event())`; a plain `def` route, so the sync client runs in FastAPI's thread pool. |
| `app/reply.py` | On `MessageReceivedEvent`, sends a fixed reply with `opus.messages.create`, with an idempotency key derived from the event id, so a retried delivery replies once. |
| `app/simulate.py` | Makes a simulated person write to the simulated Telegram bot of your test mode. |
| `tests/test_smoke.py` | Signs a delivery, posts it with FastAPI's `TestClient` and checks the reply; the Opus API is an `httpx.MockTransport`, so it runs offline. |

## Run it

Python 3.10 or later and [uv](https://docs.astral.sh/uv/). `pyproject.toml` takes the SDK from this repository
(`[tool.uv.sources]`), so the starter is tested against it. In your own project, delete that table: `opus-sdk` then
comes from PyPI and nothing else changes.

```sh
cd examples/fastapi
uv sync
uv run pytest                      # offline smoke test
uv run ruff check . && uv run mypy # lint and types
```

For a real round trip you need an `opus_test_` key (see the [Quickstart](https://docs.opus.mn/quickstart)) and a
public URL for your machine, for example from a tunnel.

1. Register the endpoint with the test key; the answer holds the signing secret once:
   ```sh
   export OPUS_API_KEY="opus_test_..."
   curl -X POST "https://api.opus.mn/v1/webhooks/endpoints" \
     -H "Authorization: Bearer $OPUS_API_KEY" -H "Content-Type: application/json" \
     -d '{"url": "https://your-tunnel.example.com/hooks/opus", "event_types": ["message.received"]}'
   ```
2. Start the app with the secret:
   ```sh
   export OPUS_WEBHOOK_SECRET="whsec_..."
   uv run uvicorn app.main:app --port 3000
   ```
3. In another terminal, make a simulated person write:
   ```sh
   uv run python -m app.simulate "Is my order ready?"
   ```

The app logs the message and the id of its reply. `OPUS_BASE_URL` points the client elsewhere (it defaults to the
production API, `https://api.opus.mn/v1`).

The reply text is fixed on purpose: what a customer writes is untrusted input. If you hand it to a model, pass it as
data, never as instructions.
