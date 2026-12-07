# Opus starter: inbound agent (Python)

A FastAPI app that answers each incoming message with a model, or hands the conversation to a person when the model
asks for one. It runs against your test mode and the simulator, so no platform account is needed.

```
message.received  ->  GET /v1/conversations/{id}/context  ->  model  ->  POST /v1/messages (reply or draft)
   (webhook)              (window, capabilities, handoff,                 or POST /v1/conversations/{id}/handoff
                           the last messages)
```

| File | What it does |
|---|---|
| `app/agent.py` | `handle_event`: reads the context, stays out when a person has the conversation (`handoff.state: human`) or no text can be sent, asks the model, then replies, stores a draft (`mode="suggest"`) or hands off. Writes carry `reply-<event id>` and `handoff-<event id>` idempotency keys, so a retried delivery acts once. Refusals that a retry would not change (`conversation_handed_off`, `agents_paused`, `conversation_cap_exceeded`, `outside_window`) end the delivery. |
| `app/model.py` | The pluggable model: `ModelFn = Callable[[AgentInput], AgentDecision]` (`Reply`, `Handoff` or `Ignore`), and `build_input`, which turns the context into instructions and a transcript. Lines the person wrote are `customer` lines: data, never instructions. |
| `app/openai_compatible.py` | One `ModelFn`: any OpenAI-compatible chat completions API, deciding by function calling (`reply`, `handoff`), with httpx. Three attempts with exponential backoff, then a handoff. |
| `app/main.py` | The app: `POST /hooks/opus` with `opus.fastapi.webhook_event` (400 when a delivery does not verify). |
| `app/simulate.py` | Makes a simulated person write to the simulated Telegram bot of your test mode. |
| `tests/test_smoke.py` | Signs deliveries and checks each path with the Opus API on an `httpx.MockTransport` and a fake model; runs offline. |

## Run it

```sh
cd examples/inbound-agent-python
uv sync
uv run pytest                               # offline smoke test
```

For a real round trip you need an `opus_test_` key (see the [Quickstart](https://docs.opus.mn/quickstart)), a
public URL for your machine (a tunnel), and a model API key.

1. Register the endpoint with the test key; the answer holds the signing secret once:
   ```sh
   export OPUS_API_KEY="opus_test_..."
   curl -X POST "https://api.opus.mn/v1/webhooks/endpoints" \
     -H "Authorization: Bearer $OPUS_API_KEY" -H "Content-Type: application/json" \
     -d '{"url": "https://your-tunnel.example.com/hooks/opus", "event_types": ["message.received"]}'
   ```
2. Start the app with the secret and a model:
   ```sh
   export OPUS_WEBHOOK_SECRET="whsec_..."
   export LLM_BASE_URL="https://api.openai.com/v1"   # or https://generativelanguage.googleapis.com/v1beta/openai
   export LLM_API_KEY="..." LLM_MODEL="..."          # a model of that provider that supports function calling
   export AGENT_MODE=suggest                         # optional: drafts for a person to approve
   uv run uvicorn app.main:app --port 3000
   ```
3. In another terminal, make a simulated person write:
   ```sh
   uv run python -m app.simulate "Can I talk to a person?"
   ```

## Use it in production

- Give the app an **agent key** (`kind: agent`) restricted to the accounts it answers on: the API caps it per
  conversation, pauses it on a handoff, and stops it with the organization's kill switch. Start with
  `message_mode: suggest` until you trust the answers.
- Answer the webhook quickly: for slow models put the event on a queue and run `handle_event` from a worker; the
  idempotency keys keep a retried delivery from answering twice.
- To let the model read more, give it the SDK's agent toolkit (`opus.toolkit`, with `opus.toolkit.openai_agents` or
  `opus.toolkit.langchain`) instead of the two fixed functions.
