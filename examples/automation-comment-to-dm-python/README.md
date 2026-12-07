# Opus starter: comment-to-DM with an agent (Python)

A rule sends one DM to everyone who comments a keyword under your Instagram or Facebook posts; when they write
back, an LLM agent answers them with the SDK's agent tools, inside the limits the API holds it to. It runs against
your test mode and the simulator, so no platform account is needed. The TypeScript twin is
[`automation-comment-to-dm-ts`](https://github.com/usukhv/opus-typescript/blob/main/examples/automation-comment-to-dm-ts/README.md).

```
comment.received --(rule, on the server)--> private_reply + tag + notify --> automation.matched {reply_grant}
                                                                                  |
         backend: POST /v1/automation-runs/{run}/reply-tokens  <------------------+  (once, with the backend key)
                                                                                  |
message.received (the person writes back) --> agent turn over a toolkit of that reply token:
         get_conversation_context -> model -> send_message | request_handoff
```

| File | What it does |
|---|---|
| `app/rule.py` | `comment_to_dm_rule`: the C7 rule (`on: comment.received`, keywords, `private_reply`, `tag`, `notify` with a reply token grant). `set_up_rule`: sets the account's bot disclosure when asked, creates the rule **disabled**, dry-runs it (`POST /v1/automations/{id}/test`) on a sample comment and enables it only when every action would run. |
| `app/handler.py` | `Handler.handle`: on `automation.matched` redeems the run's `reply_grant` once, with the backend key, and keeps the reply token; on `message.received` in that conversation runs the agent with a toolkit of the token; notes `automation.skipped` and `automation.action_failed`. |
| `app/agent.py` | `run_agent_turn`: reads the context (stays out when a person has the conversation or no text can be sent), then lets the model call `send_message` or `request_handoff`. The starter fixes the conversation, the idempotency keys (`agent-<event id>-<n>`, `handoff-<event id>`) and the disclosure. |
| `app/chat.py` | `ChatFn`, and `chat_completions`: any OpenAI-compatible chat completions API with tool calling, with httpx, three attempts with backoff. When it fails the conversation goes to a person. |
| `app/sessions.py` | The reply tokens by conversation, in memory (one process). |
| `app/main.py` | The FastAPI app: `POST /hooks/opus` with `opus.fastapi.webhook_event` (400 when a delivery does not verify). |
| `app/create_rule.py`, `app/simulate.py` | Create the rule; play a commenter and their reply in test mode. |
| `tests/test_smoke.py` | Offline: the Opus API on an `httpx.MockTransport` (it tells the backend key from the reply token), the model scripted. |

## What the server holds the rule and the agent to

These are enforced by the API, whatever this code does:

- **One DM per person and post**, within 7 days of the comment, and at most the account's private reply budget
  per hour (Meta allows 750; lower it with `PUT /v1/accounts/{id}/automation-settings`). A rule never answers
  what the account itself wrote.
- **Reply grant, not a token.** `automation.matched` carries `reply_grant` (run, conversation, expiry), never a
  secret. Only a key holding `inbox:send` that sees the conversation can redeem it, once, before it expires
  (`409 invalid_transition` after). The reply token it returns can read, answer and hand off that one
  conversation, counts against the issuing key's caps and stops with the kill switch (`POST /v1/agents/pause`).
- **Handoff.** `request_handoff` closes the conversation to agent keys (and their reply tokens) until a person
  resumes it; the agent then gets `409 conversation_handed_off`, which ends its turn. Rules stay out of a handed-off
  conversation too.
- **Bot disclosure** is the merchant's choice: `DISCLOSURE_TEXT` turns on the account's disclosure, which the
  rule's private reply carries. When the DM went without it and `BOT_DISCLOSURE` is set, the agent puts that text
  before its own first message.
- **24 hour window**: the agent answers only while the conversation can take text (`capabilities.can_send`).

## Keys and scopes

One key with these scopes, or two keys:

| Who | Scopes | Preset |
|---|---|---|
| `app.create_rule` | `automations:write`, `automations:read` (the dry run), `accounts:read` | `marketer` has them |
| The app (redeems grants, so the reply tokens can read and send) | `inbox:read`, `inbox:send` | `responder` has them |
| `app.simulate` (test mode only) | `comments:write`, `inbox:write`, `accounts:read` | |

Give the app a key of `kind: agent`: the reply tokens it redeems are agent tokens, so the per-conversation cap
(10 messages an hour by default), handoff and the kill switch apply to them.

## Run it

```sh
cd examples/automation-comment-to-dm-python
uv sync
uv run pytest                               # offline smoke test
```

For a real round trip in test mode you need an `opus_test_` key (see the
[Quickstart](https://docs.opus.mn/quickstart)), a public URL for your machine (a tunnel) and a model API key.

1. Create the rule (dry run first; it stays disabled if the dry run says it would not run):
   ```sh
   export OPUS_API_KEY="opus_test_..."
   DISCLOSURE_TEXT="Automated reply." uv run python -m app.create_rule
   ```
2. Register the endpoint for the events the starter reads; the answer holds the signing secret once:
   ```sh
   curl -X POST "https://api.opus.mn/v1/webhooks/endpoints" \
     -H "Authorization: Bearer $OPUS_API_KEY" -H "Content-Type: application/json" \
     -d '{"url": "https://your-tunnel.example.com/hooks/opus",
          "event_types": ["automation.matched", "automation.skipped", "automation.action_failed", "message.received"]}'
   ```
3. Start the app:
   ```sh
   export OPUS_WEBHOOK_SECRET="whsec_..." AUTOMATION_ID="aut_..."
   export LLM_BASE_URL="https://api.openai.com/v1" LLM_API_KEY="..." LLM_MODEL="..."   # tool calling
   uv run uvicorn app.main:app --port 3000
   ```
4. In another terminal, comment as a simulated person, then write back as the same person:
   ```sh
   uv run python -m app.simulate comment "What is the price?"
   uv run python -m app.simulate reply "Do you deliver to Darkhan?"
   ```

`GET /v1/automations/{id}/runs` shows each run and what each action did; `GET /v1/automations/{id}/stats` counts
them.

## Use it in production

- Keep the sessions where every replica sees them (Redis, your database), and never log a reply token.
- The grant lives `expires_in` seconds (60 to 3600, the rule sets 3600) and so does the token. After it the
  conversation is your team's; to keep the agent on it longer, issue a fresh token with
  `opus.reply_tokens.create(conversation_id)` from the backend.
- Answer the webhook quickly: for slow models put the event on a queue and run `Handler.handle` from a worker; the
  idempotency keys keep a retried delivery from answering twice.
- `public_reply` (a public answer under the comment) is not in this rule because test mode has no simulator for
  it yet; add it in live mode with `{"type": "public_reply", "variants": [...]}`.
