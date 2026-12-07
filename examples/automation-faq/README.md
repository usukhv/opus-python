# Opus starter: FAQ answers from a local vector store (Python)

A FastAPI app that answers each incoming message from a small FAQ when it is sure, and otherwise tells the person
a colleague will answer and hands the conversation to a person. The FAQ is the starter's own file, searched in
memory: no vector database and no embedding service are needed by default. The example content is a small online
shop in Ulaanbaatar, in Mongolian. It runs against your test mode and the simulator, so no platform account is
needed.

```
message.received  ->  GET /v1/conversations/{id}/context  ->  asks for a person?  -- yes -->  handoff
   (webhook)              (handoff state, can it send)            | no
                                                                  v
                                       search the FAQ (cosine similarity of embeddings)
                         best >= FAQ_THRESHOLD and leads the next by FAQ_MARGIN?
                           | yes                                       | no
                           v                                           v
             POST /v1/messages (the answer;               POST /v1/messages (a holding message)
             the short one on SMS)                        then POST /v1/conversations/{id}/handoff
```

| File | What it does |
|---|---|
| `app/faq.py` | `handle_event`: stays out when a person has the conversation (`handoff.state: human`) or no text can be sent; hands off at once when the person asks for one (`хүнтэй`, `ажилтан`, `оператор`, `human`, ...); answers when the best entry scores at least `FAQ_THRESHOLD` and leads the next entry by `FAQ_MARGIN`; else a holding message and a handoff whose reason names the best entry and its score. Writes carry `faq-<event id>`, `faq-hold-<event id>` and `handoff-<event id>` idempotency keys, so a retried delivery acts once. Refusals a retry would not change (`conversation_handed_off`, `agents_paused`, `conversation_cap_exceeded`, `outside_window`) end the delivery. |
| `app/store.py` | `VectorStore`: every question of every entry embedded once at startup; `search` returns the best entries with their score and the closest question. `load_faq` reads the FAQ file. |
| `app/embeddings.py` | The `Embedder` protocol, the local `HashingEmbedder` (the default) and `OpenAICompatibleEmbedder`; `embedder_from_env` picks one. |
| `app/text.py` | `normalize` (the normalization Opus rules use for keywords) and `sms_segments` (GSM-7 or UCS-2, and the segments). |
| `app/data/faq.json` | The FAQ: `id`, `questions` (the ways people ask, Mongolian with a few English ones), `answer`, `sms` (a short answer that fits one SMS segment), `tags`. |
| `app/main.py` | The app: `POST /hooks/opus` with `opus.fastapi.webhook_event` (400 when a delivery does not verify). The store is built at startup, so a bad file or embedding setting fails at once. |
| `app/ask.py` | Searches the FAQ offline and prints the scores, to tune the threshold. |
| `app/simulate.py` | Makes a simulated person write to the test Telegram bot, or the test Facebook Page with `--channel messenger`. |
| `tests/` | `test_store.py`: normalization, the embedder, paraphrases, typos and unrelated questions against the threshold, SMS segments. `test_smoke.py`: signed deliveries with the Opus API on an `httpx.MockTransport`; offline. |

## The store and the embedding provider

The default `HashingEmbedder` runs locally and is deterministic: it hashes the words and the character 3-grams of
the normalized text (question particles such as `вэ`, `уу`, `болох` left out) into 512 dimensions. It matches
wording, not meaning: a paraphrase that shares words or word stems scores high, a typo costs only a few 3-grams,
and text typed without the marks of `ө` and `ү` (`хургэлт` for `хүргэлт`) is the same text. It does not know
that two different words mean the same thing; add the ways people ask to `questions`, or plug in a model:

| Variable | Meaning |
|---|---|
| `EMBEDDING_PROVIDER` | `hashing` (the default, nothing external) or `openai`: any OpenAI-compatible `/embeddings` API (OpenAI, Gemini's OpenAI endpoint, Ollama, vLLM) |
| `EMBEDDING_BASE_URL` | Base URL before `/embeddings`; `https://api.openai.com/v1` by default |
| `EMBEDDING_API_KEY`, `EMBEDDING_MODEL` | The provider's key and model, required with `openai` |
| `FAQ_PATH` | Another FAQ file of the same shape |

For another backend (a vector database, a local model) write a class with `name`, `dimensions` and
`embed(texts) -> list[list[float]]` and pass `VectorStore(load_faq(), YourEmbedder())` to `create_app`. The
in-memory store is right for a few hundred entries; past thousands, use a vector database.

## Threshold and margin

| Variable | Default | Meaning |
|---|---|---|
| `FAQ_THRESHOLD` | `0.55` | The best entry's cosine similarity must reach it, or a person answers |
| `FAQ_MARGIN` | `0.08` | The best entry must lead the next one by this much; a question two entries fit about equally goes to a person |
| `FAQ_SMS_MAX_SEGMENTS` | `1` | On SMS, the entry's `sms` answer is sent when the full answer would take more segments |

The defaults are tuned for the hashing embedder and the example FAQ: the paraphrases and typos in the tests scored
0.58 to 1.0, unrelated questions 0 to 0.50 (a shared word such as `цаг` in `Цаг агаар` lifts one), and a looser
paraphrase such as `Бараагаа буцаах боломжтой юу` (0.49) goes to a person. A wrong answer costs more than a
handoff, so the threshold leans to a person. Tune it on your own FAQ, and again whenever you change the
embedder (a model's scores sit in another range):

```sh
uv run python -m app.ask "Хүргэлт хэд хоног вэ?" "Цаг агаар ямар байна?"
```

## Mongolian text and SMS segments

The FAQ, the holding message and the matching are in Mongolian Cyrillic. On SMS, Cyrillic needs UCS-2: **70
characters fit one segment, and a longer message is sent in parts of 67**, each billed as a segment (GSM-7 Latin
text gets 160 and 153). The long answers take two or three segments, so every entry has an `sms` answer of one
segment, which the starter sends on the SMS channel; `tests/test_store.py` checks every `sms` answer and the
holding message fit. `POST /v1/sms/estimate` (`estimate_sms` in the toolkit) gives the API's own count before a send.

Inbound SMS does not reach webhooks yet (the SMS gateway's inbound side is not connected), so on SMS this path
runs once it is; the Telegram, Messenger, Instagram and WhatsApp channels work now.

## Rules

No automation rule (C7) is needed: the answer comes from the search, which a rule cannot do. A keyword rule can sit
beside the starter, for instance to tag the contacts who ask about delivery for a later broadcast:
`{"on": "message.received", "match": {"keywords": ["хүргэлт"]}, "actions": [{"type": "tag", "tags": ["asked_delivery"]}]}`
(needs `automations:write`).

## Keys and scopes

| Who | Scopes | Preset |
|---|---|---|
| The server | `inbox:read` (context), `inbox:send` (answers and handoffs) | `responder` covers it |
| `simulate` (test mode only) | `inbox:write`, `accounts:read` | |

Give the server a key of `kind: agent` restricted to the accounts it answers on: the API then caps it per
conversation (10 messages an hour by default), keeps it out of conversations handed to a person and stops it with
the organization's kill switch (`POST /v1/agents/pause`).

## Run it

```sh
cd examples/automation-faq
uv sync
uv run pytest                               # offline tests
```

For a real round trip you need an `opus_test_` key (see the [Quickstart](https://docs.opus.mn/quickstart)) and
a public URL for your machine (a tunnel).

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
   uv run python -m app.simulate "Хүргэлт хэд хоног вэ?"           # answered
   uv run python -m app.simulate "Цаг агаар ямар байна?"           # a holding message and a handoff
   uv run python -m app.simulate --channel messenger "Хүнтэй ярих"   # handed off at once
   ```

The app logs each event's outcome. A handed-off conversation shows `handoff.state: human` in its context until a
person resumes it (`POST /v1/conversations/{id}/resume`).

## Use it in production

- Keep the FAQ in your own system and rebuild the store when it changes; the store is read once at startup.
- Answer the webhook quickly: with a remote embedding provider put the event on a queue and run `handle_event`
  from a worker; the idempotency keys keep a retried delivery from answering twice.
- Read the handoff reasons: the questions that fell below the threshold are the entries your FAQ is missing.
