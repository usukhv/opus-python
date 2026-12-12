# Opus Python SDK

The official Python client for the [Opus API](https://docs.opus.mn), the messaging and social media API for
developers and AI agents: messaging on WhatsApp, Messenger, Instagram, Telegram and SMS, publishing to Facebook,
Instagram and Threads, comments, leads, ads and insights, with signed webhooks.

- A sync client (`Opus`) and an asyncio client (`AsyncOpus`) with the same namespaces and methods.
- Typed all the way: responses are pydantic models, parameters are keyword arguments a type checker verifies.
  Both are generated from the Opus OpenAPI document.
- Retries with backoff, automatic idempotency keys, cursor pagination, typed errors with fix hints.
- A webhook toolkit: signature verification (both schemes, secret rotation), typed events and a FastAPI
  dependency.
- Three dependencies: `httpx`, `pydantic` (v2) and `typing-extensions`. Python 3.10 or later.

> **Status: preview (0.x).** The SDK's own interface may still change in a minor release (see
> [Versioning](#versioning)). It covers the same surface as the
> TypeScript SDK (`@opusmn/sdk`): the platform core of the API (the calling key, workspaces, API keys, webhooks, the
> event log, the audit log, the request log, usage and analytics) and the domain resources: accounts, connect sessions, conversations,
> messages, posts, comments, SMS and the Meta resources (leads, ads, insights, Threads, WhatsApp, conversions).
> Anything newer than the SDK is reachable with [`opus.request()`](#operations-not-covered-yet).

## Install

```sh
pip install opus-sdk
```

Each version on PyPI is built and published by the release workflow of the SDK's public repository with trusted
publishing; every file carries a digital attestation tying it to its source commit.

The distribution is `opus-sdk`; the package you import is `opus`.

## Quickstart

Create a key in the dashboard and keep it on your server:

```sh
export OPUS_API_KEY=opus_live_...
```

```python
from opus import Opus

opus = Opus()  # reads OPUS_API_KEY

me = opus.me.retrieve()
print(me.organization.name, me.key.scopes)

workspace = opus.workspaces.create(external_id="customer-42", name="Blue Sky Cafe")

for key in opus.api_keys.list():
    print(key.id, key.status)
```

With asyncio, every call is awaited and lists are iterated with `async for`:

```python
import asyncio

from opus import AsyncOpus


async def main() -> None:
    async with AsyncOpus() as opus:
        me = await opus.me.retrieve()
        async for key in await opus.api_keys.list():
            print(key.id, key.status)


asyncio.run(main())
```

The examples below use the sync client; the async one differs only by `await` and `async for`.

## Configuration

```python
opus = Opus(
    api_key=os.environ["OPUS_API_KEY"],  # the default
    timeout=30,  # seconds per attempt, default 60
    max_retries=3,  # default 2
)
```

| Option | Default | Notes |
|---|---|---|
| `api_key` | `OPUS_API_KEY` | Sent as `Authorization: Bearer <key>`. |
| `base_url` | `OPUS_BASE_URL`, then the environment's URL | Include `/v1`. Wins over `environment`. |
| `environment` | `"production"` | `"production"`: `https://api.opus.mn/v1` (the only one; `base_url`/`baseURL` for anything else). |
| `version` | the SDK's API version | The `Opus-Version` header. See [Versioning](#versioning). |
| `timeout` | `60` | Seconds per attempt; a timed-out attempt is retried. |
| `max_retries` | `2` | Retries after the first attempt. `0` turns retries off. |
| `default_headers` | none | Headers added to every request. |
| `webhook_secret` | `OPUS_WEBHOOK_SECRET` | Default secret for `opus.webhooks.unwrap()`; a list (or comma-separated in the variable) while a rotated secret overlaps. |
| `http_client` | a new `httpx.Client` (`httpx.AsyncClient`) | Your own client, for proxies, transports or tests. The SDK does not close it. |

The client holds a connection pool: build it once and reuse it. Close it with `opus.close()`
(`await opus.aclose()`), or use it as a context manager.

Every method takes `request_options`, overriding the client for that call:
`{"timeout", "max_retries", "idempotency_key", "headers"}`.

```python
opus.api_keys.list(limit=10, request_options={"timeout": 5})
```

## Resources

| Namespace | Methods | API |
|---|---|---|
| `opus.me` | `retrieve()` | `GET /v1/me` |
| `opus.workspaces` | `create(**params)`, `retrieve(id)`, `list(**params)` | `/v1/workspaces` |
| `opus.api_keys` | `create(**params)` (`preset` or `scopes`), `list(**params)`, `presets()`, `revoke(id)` | `/v1/api-keys` |
| `opus.webhooks.endpoints` | `create(**params)`, `list(**params)`, `update(id, **params)`, `rotate_secret(id, **params)`, `stats(id, **params)`, `disable(id)`, `enable(id)` | `/v1/webhooks/endpoints` |
| `opus.webhooks.deliveries` | `list(**params)`, `redeliver(id)` | `/v1/webhooks/deliveries` |
| `opus.webhooks` | `send_test_event()`, `unwrap(...)`, `verify(...)` | `POST /v1/webhooks/test`, signatures |
| `opus.events` | `list(**params)`, `retrieve(id)` | `/v1/events` |
| `opus.audit` | `list(**params)` | `GET /v1/audit` |
| `opus.requests` | `list(**params)`, `retrieve(id)` | `/v1/requests` |
| `opus.usage` | `retrieve(**params)` | `GET /v1/usage` |
| `opus.analytics` | `summary(**params)`, `requests(**params)`, `messages(**params)`, `webhooks(**params)`, `automations(**params)`, `broadcasts(**params)`, `protocols(**params)` | `/v1/analytics/...` |
| `opus.accounts` | `list(**params)`, `retrieve(id)`, `link(id, **params)` (deep link with a ref), `update(id, **params)`, `disconnect(id)`, `connect_telegram(**params)`, `retrieve_automation_settings(id)`, `update_automation_settings(id, **params)` | `/v1/accounts`, `/v1/accounts/{id}/automation-settings` |
| `opus.automations` | `create(**params)`, `list(**params)`, `retrieve(id)`, `update(id, **params)`, `delete(id)`, `enable(id)`, `disable(id)`, `test(id, **params)` (dry run), `list_runs(id, **params)`, `stats(id, **params)`, `list_versions(id, **params)` | `/v1/automations` |
| `opus.broadcasts` | `create(**params)`, `dry_run(**params)`, `list(**params)`, `retrieve(id)`, `list_recipients(id, **params)`, `cancel(id)`, `approve(id)` | `/v1/broadcasts` |
| `opus.approvals` | `list(**params)`, `retrieve(id)`, `approve(id, **params)`, `reject(id, **params)` | `/v1/approvals` |
| `opus.notification_routes` | `create(**params)`, `list(**params)`, `retrieve(id)`, `update(id, **params)`, `delete(id)` | `/v1/notification_routes` |
| `opus.team` | `members.list(**params)`, `channels.create/list/retrieve/update`, `channels.list_members(id)`, `channels.add_member(id, **params)`, `channels.remove_member(id, member)`, `messages.create(channel_id, **params)`, `messages.list(channel_id, **params)`, `channels.mark_read(id, **params)`, `messages.retrieve/update/delete`, `messages.list_replies(id, **params)`, `messages.choose(id, **params)`, `messages.add_reaction(id, **params)`, `messages.remove_reaction(id, name)`, `mentions.list(**params)`, `digest_subscriptions.create/list/retrieve/update/delete` | `/v1/team/...` |
| `opus.tasks` | `create(**params)`, `list(**params)`, `retrieve(id)`, `update(id, **params)`, `delete(id)`, `merge(id, **params)`, `list_comments(id, **params)`, `add_comment(id, **params)`, `list_activity(id, **params)` | `/v1/tasks` |
| `opus.task_states` | `list(**params)`, `create(**params)`, `update(id, **params)`, `delete(id)` | `/v1/task_states` |
| `opus.connect.sessions` | `create(**params)`, `retrieve(id)` | `/v1/connect/sessions` |
| `opus.ebarimt` | `create_merchant(**params)`, `list_merchants(**params)`, `retrieve_merchant(id)`, `create_merchant_verification(id, **params)` (DAN), `taxpayer(reg_no)`, `issue_receipt(**params)`, `list_receipts(**params)`, `retrieve_receipt(id)`, `void_receipt(id)`, `cancel_void_request(id)` | `/v1/ebarimt/...` |
| `opus.ai` | `list_models()`, `create_chat_completion(**params)` (answers whole; stream with the OpenAI SDK), `create_embeddings(**params)`, `provider_keys.create/list/retrieve/update/delete`, `token_caps.list/retrieve/set`, `agents.create/list/retrieve/update/delete/list_runs`, `agent_runs.retrieve` (hosted agents), `agents.create_schedule/list_schedules`, `agent_schedules.retrieve/update/delete`, `agents.list_suggestions`, `agent_suggestions.retrieve/accept/dismiss`, `agents.employ(id, **params)`, `memories.create/list/retrieve/update/delete/decide` | `/v1/ai/...` |
| `opus.knowledge` | `bases.create/list/retrieve/update/delete`, `bases.search(base_id, **params)`, `documents.create(base_id, **params)`, `documents.list/retrieve/reindex/delete` | `/v1/knowledge/...` |
| `opus.protocols` | `list(**params)`, `update(protocol, **params)` | `/v1/protocols` |
| `opus.connections` | `list(**params)` | `/v1/connections` |
| `opus.widgets` | `create(**params)`, `list(**params)`, `retrieve(id)`, `update(id, **params)`, `delete(id)` | `/v1/widgets` |
| `opus.email` | `create_inbox(**params)`, `create_domain(**params)`, `list_domains(**params)`, `retrieve_domain(id)`, `verify_domain(id)`, `delete_domain(id)` | `/v1/email/domains`, `POST /v1/accounts/email` |
| `opus.conversations` | `list(**params)`, `retrieve(id)`, `mark_read(id)` | `/v1/conversations` |
| `opus.contacts` | `list(**params)`, `retrieve(id)`, `update(id, **params)`, `delete(id)`, `add_tags(id, **params)`, `remove_tag(id, tag)`, `bulk_tag(**params)`, `list_subscriptions(id)`, `set_subscriptions(id, **params)`, `list_notes(id, **params)`, `create_note(id, **params)`, `delete_note(id, note_id)`, `imports.create/retrieve` | `/v1/contacts` |
| `opus.messages` | `create(**params)`, `send(conversation_id, **params)`, `retrieve(id)`, `list(conversation_id, **params)`, `wait_for(id, ...)`, `send_and_wait(conversation_id, ..., **params)` | `POST /v1/messages`, `/v1/conversations/{id}/messages`, `/v1/messages/{id}` |
| `opus.test_helpers` | `simulate_message(**params)`, `simulate_comment(**params)`, `simulate_lead(**params)`, `simulate_inbound_sms(**params)`, `disconnect_account(id)`, `reconnect_account(id)` (an `opus_test_` key only; the sender, `from` in the API, is `from_=`) | `/v1/test_helpers/...` |
| `opus.sandbox` | `claim(**params)` | `POST /v1/sandbox/claim` |
| `opus.posts` | `create(**params)`, `retrieve(id)`, `list(**params)`, `update(id, **params)`, `delete(id)`, `wait_for(id, ...)` | `/v1/posts` |
| `opus.comments` | `list(**params)`, `retrieve(id)`, `reply(id, **params)`, `private_reply(id, **params)`, `hide(id)`, `unhide(id)`, `delete(id)` | `/v1/comments` |
| `opus.sms.messages` | `send(**params)`, `retrieve(id)`, `list(**params)`, `wait_for(id, ...)`, `send_and_wait(..., **params)` | `/v1/sms/messages` |
| `opus.sms` | `estimate(**params)`, `senders.list()`, `opt_outs.add(**params)`, `opt_outs.list(**params)`, `opt_outs.remove(id)` | `/v1/sms/estimate`, `/v1/sms/senders`, `/v1/sms/opt-outs` |
| `opus.meta.leads` | `list(**params)`, `forms.list(account_id, **params)`, `forms.create(account_id, **params)`, `forms.list_leads(account_id, form_id, **params)` | `/v1/leads`, `/v1/accounts/{id}/lead-forms` |
| `opus.meta.ads` | `campaigns.list/create`, `ad_sets.list/create`, `ads.list/create` (each `(account_id, **params)`), `update_object(account_id, object_id, **params)`, `insights(account_id, **params)` | `/v1/accounts/{id}/ads/...` |
| `opus.meta.insights` | `account(account_id, **params)`, `post(post_id, **params)`, `platform_post(account_id, platform_post_id, **params)`, `list_platform_posts(account_id, **params)` | `/v1/accounts/{id}/insights`, `/v1/posts/{id}/insights`, `/v1/accounts/{id}/platform-posts` |
| `opus.meta.threads` | `list_replies(account_id, media_id, **params)`, `list_mentions(account_id, **params)`, `create_reply(account_id, media_id, **params)`, `hide_reply(account_id, reply_id)`, `unhide_reply(account_id, reply_id)` | `/v1/accounts/{id}/threads/...` |
| `opus.meta.whatsapp` | `retrieve_phone(account_id)`, `templates.list(account_id, **params)`, `templates.create(account_id, **params)`, `start_conversation(account_id, **params)` | `/v1/accounts/{id}/whatsapp/...` |
| `opus.meta.conversions` | `send(conversation_id, **params)` | `POST /v1/conversations/{id}/events` |

The namespaces and methods are those of the TypeScript SDK in snake_case (`apiKeys.list` is `api_keys.list`,
`sendAndWait` is `send_and_wait`). Ids are positional; everything else is a keyword argument with the API's own
name (`external_id`, `workspace_id`), so the [API reference](https://docs.opus.mn) applies as written.

Results are pydantic models with the API's member names: `message.status`, `page.has_more`. Times are strings in
RFC 3339, as on the wire. `model.to_dict()` gives plain data; a member the SDK does not know yet is kept and
readable. Models and parameter types are importable by name:
`from opus.types import ApiKey, Workspace, Message, Post, MessageSendParams`.

### Events and analytics

The event log holds the same events webhooks deliver, in order; each item is the model of its event type (see
[Typed events](#typed-events)). Its last page still carries a cursor: iteration stops there, and passing that
cursor later returns only newer events.

```python
page = opus.events.list(type="message.received")
for event in page:
    print(event.id, event.type)
while page.has_next_page():
    page = page.next_page()
resume_from = page.next_cursor  # store it; opus.events.list(type="message.received", cursor=resume_from) later
```

Analytics are hourly and daily rollups of your own traffic, each answered in one page:

```python
summary = opus.analytics.summary(since="2026-11-01", until="2026-11-13", granularity="day")
print(summary.requests.requests, summary.requests.latency_ms.p95, summary.requests.top_errors)

per_key = opus.analytics.requests(group_by="api_key")
telegram = opus.analytics.messages(channel="telegram", granularity="hour")
rules = opus.analytics.automations(group_by="automation", granularity="day")
sends = opus.analytics.broadcasts(group_by="broadcast", granularity="day")
deliveries = opus.webhooks.endpoints.stats("we_...", granularity="day")
```

### Accounts and connecting

```python
# Send your customer to a hosted connect flow, then list what they connected.
session = opus.connect.sessions.create(
    workspace_id=workspace.id,
    providers=["facebook", "instagram"],
    redirect_url="https://example.com/connected",
)

for account in opus.accounts.list(workspace_id=workspace.id, status="active"):
    print(account.id, account.status)

# A Telegram bot connects with its BotFather token, without the hosted flow.
bot = opus.accounts.connect_telegram(workspace_id=workspace.id, bot_token=os.environ["BOT_TOKEN"])
```

### Conversations and messages

```python
for conversation in opus.conversations.list(account_id=bot.id):
    for message in opus.messages.list(conversation.id, limit=50):
        print(message.direction, message.text)

queued = opus.messages.send("conv_...", text="Your order is ready.")
print(queued.id, queued.status)  # "queued": see "Asynchronous operations"
```

### Team chat, tasks and agent schedules

The people and hosted agents of a workspace talk in channels, threads and direct messages, and share a task board.
Mentions are written in the text as `<@usr_...>` and `<@agt_...>`. No `team_message.*` event carries the text: read
the message when one arrives.

```python
members = opus.team.members.list(workspace_id="ws_...").data
channel = opus.team.channels.create(workspace_id="ws_...", kind="public", name="support")
root = opus.team.messages.create(channel.id, text="<@agt_...> can you check order 1042?")
for reply in opus.team.messages.list_replies(root.id):
    print(reply.author, reply.text)

task = opus.tasks.create(workspace_id="ws_...", title="Refund order 1042", assignee="agt_...")
opus.tasks.add_comment(task.id, text="<@usr_...> refunded.")
opus.tasks.update(task.id, state_category="done")  # a done or canceled state closes it

# A hosted agent with a `schedule` trigger runs on each cron slot for its target contacts.
opus.ai.agents.create_schedule(
    "agt_...",
    cron="0 9 * * 1",
    timezone="Asia/Ulaanbaatar",
    target={"type": "segment", "segment_id": "seg_..."},
    prompt="Remind them of their open order.",
)
```

### Posts and comments

```python
group = opus.posts.create(account_ids=["acct_..."], text="We open at 9 tomorrow.")
published = opus.posts.wait_for(group.posts[0].id)

for comment in opus.comments.list(account_id="acct_..."):
    if not comment.from_self:
        opus.comments.reply(comment.id, text="Thank you!")
```

### SMS

```python
estimate = opus.sms.estimate(to="+97699112233", text="Your code is 4821")
sms = opus.sms.messages.send(to="+97699112233", text="Your code is 4821", category="otp")
opus.sms.opt_outs.add(phone="+97699112233")
```

### e-barimt

Mongolian tax receipts for an `active` seller of the organization (a key granted `ebarimt:write` by name). Use one
idempotency key per sale and repeat it on a retry: a key never issues a second receipt, and a receipt whose outcome is
`unknown` is settled only by repeating the same key, never a new one. The `lottery` and `qr_data` of a person's receipt
come only in the answer that issued it: show them to the buyer and never store them.

```python
receipt = opus.ebarimt.issue_receipt(
    merchant_id="emr_...",
    amount=180000,
    name="Guitar group lesson",
    request_options={"idempotency_key": "order-1042"},
)
if receipt.status == "unknown":
    pass  # e-barimt got it, the answer was lost: ask again later with the same key.
else:
    show_to_buyer(receipt.lottery, receipt.qr_data)

# A person's key voids; an agent key only asks, and a person approves or declines it.
asked = opus.ebarimt.void_receipt(receipt.id)
if asked.void_request is not None and asked.void_request.status == "pending_approval":
    opus.ebarimt.cancel_void_request(receipt.id)
```

### Meta resources

Leads, ads, insights, Threads, WhatsApp and conversions live under `opus.meta`. Most take the connected account's id
first:

```python
for lead in opus.meta.leads.list(account_id="acct_..."):
    print(lead.id)

campaign = opus.meta.ads.campaigns.create("acct_...", name="Autumn")
opus.meta.ads.update_object("acct_...", campaign.provider_id, status="paused")

metrics = opus.meta.insights.account("acct_...", metric="reach,views", period="day")

opus.meta.threads.create_reply("acct_...", "17901234567890123", text="Thank you!")

started = opus.meta.whatsapp.start_conversation(
    "acct_...",
    to="+97699112233",
    template={"name": "order_ready", "language": "en"},
)

opus.meta.conversions.link_dataset("acct_...")  # a WhatsApp number: its WhatsApp Business Account's dataset, once
opus.meta.conversions.send(started.conversation.id, event_name="Purchase", value=25000, currency="MNT")
```

## Asynchronous operations

Operations that act on a platform answer `202` with the resource before the work is done: `messages.send` and
`sms.messages.send` return a message in `status: queued`, `posts.create` a `post_group` of `scheduled` posts,
`meta.threads.create_reply` a `threads_reply_job`. The final state arrives through webhooks (`message.sent`,
`message.failed`, `post.published`, ...), which is the right way for servers. For scripts and agents there are
three ways to wait in line:

```python
# 1. Ask the API to hold the request: up to 30 seconds. Still a 202; still "queued" if the time ran out.
message = opus.messages.send("conv_...", text="Hello", wait=10)

# 2. Send and wait: the server-side wait first, then polling GET /v1/messages/{id}.
sent = opus.messages.send_and_wait("conv_...", text="Hello", timeout=45)
if sent.status == "failed" and sent.last_error:
    print(sent.last_error.code)

# 3. Wait for a resource you already have the id of.
later = opus.messages.wait_for(message.id, timeout=120)
```

`wait_for` exists on `opus.messages`, `opus.sms.messages` and `opus.posts`; `send_and_wait` on the first two. All
take the same keyword arguments:

| Argument | Default | Notes |
|---|---|---|
| `timeout` | `60` | Seconds in total. When it runs out the helper raises `OpusWaitTimeoutError`, whose `resource` is the resource as last seen. Nothing failed: the work is still in progress. |
| `poll_interval` | `1` | Seconds before the first poll; each later delay is half as long again, up to 5 seconds. |
| `until` | final statuses | Your own test of "done", for example `lambda m: m.status == "delivered"`. |
| `initial` (`wait_for` only) | none | The resource as already known, to skip the first request. |

A resource that ends as `failed` is **returned, not raised**: check `status` and `last_error`. By default a message
is final at `sent`, `delivered`, `read` or `failed`; an SMS at `sent`, `delivered` or `failed`; a post at
`published`, `failed` or `deleted`. A status the SDK does not know keeps the wait going. A post or SMS scheduled for
later stays `scheduled` or `queued` until its time, so pick `timeout` accordingly. The send itself goes out once:
it carries an `Idempotency-Key`, and only the `GET` is repeated. Only `messages.send` takes the server-side `wait`;
a `threads_reply_job` has no wait helper yet: read it again with the reply job retrieve method. With `AsyncOpus`,
cancel the task to end a wait early.

## Errors

Every failure raises an `OpusError`. Responses with an error status raise a subclass named after the status,
carrying the API's problem details:

```python
from opus import Opus, OpusError, PermissionDeniedError, RateLimitError

try:
    opus.api_keys.create(scopes=["keys:write"])
except PermissionDeniedError as err:
    if err.code == "insufficient_scope" and err.details:
        print(err.details["required_scope"], err.hint)
    raise
except RateLimitError as err:
    print(f"retry in {err.retry_after} s")
    raise
except OpusError as err:
    print(err.status, err.code, err.message, err.request_id, err.doc_url)
    raise
```

| Attribute | Meaning |
|---|---|
| `status` | HTTP status; `None` when no response arrived |
| `code` | Stable machine code (`outside_window`, `insufficient_scope`, ...). Branch on this, never on the message |
| `error_type` | `invalid_request`, `authentication`, `permission`, `not_found`, `conflict`, `rate_limit`, `platform`, `api` |
| `request_id` | `X-Request-Id`; quote it to support |
| `retryable`, `retry_after` | Whether repeating may succeed, and after how many seconds |
| `hint` | How to fix the request, written for people and AI agents |
| `details` | Machine-readable context of the code |
| `doc_url` | The code's documentation page |
| `field`, `headers`, `problem` | The field at fault, the response headers, the full error body |

| Class | When |
|---|---|
| `BadRequestError` | 400 |
| `AuthenticationError` | 401 |
| `PermissionDeniedError` | 403 |
| `NotFoundError` | 404 |
| `ConflictError` | 409 |
| `UnprocessableEntityError` | 422 |
| `RateLimitError` | 429 |
| `InternalServerError` | 5xx |
| `OpusAPIError` | Any other error status (the base of the classes above) |
| `OpusConnectionError` | No response: DNS, TCP, TLS, reset |
| `OpusTimeoutError` | No response within `timeout` (a kind of `OpusConnectionError`) |
| `OpusWaitTimeoutError` | A `wait_for` or `send_and_wait` helper ran out of time; `resource` holds the resource as last seen |
| `WebhookVerificationError` | A webhook did not verify |

Unknown codes and enum values are expected: the API adds them within a version, and the models accept any string.
A plain `OpusError` with a status is raised when a successful answer does not fit the SDK's models at all; that
means the SDK is older than a breaking API version, and `opus.request()` still reads the raw body.

## Retries

Failed requests are retried twice by default, with exponential backoff (0.5 s, 1 s, 2 s, ... up to 8 s, minus up to
25% jitter), on:

- connection errors and timeouts,
- `408`, `429`, `5xx`,
- `409 idempotency_in_progress`.

When the API says how long to wait (`retry_after` in the body or `Retry-After`), the SDK waits exactly that, up to 60
seconds. A longer wait, such as a daily cap that resets at midnight UTC, is not waited out: the `RateLimitError` is
raised at once with its `retry_after`.

A write is retried only when repeating cannot run it twice. Writes that take an `Idempotency-Key` are safe. Two
writes do not take one because their answer holds a secret, `api_keys.create` and `webhooks.endpoints.create`; they
are retried only after a `429`, which means the API did not run them. The same holds for
`accounts.connect_telegram` and `connect.sessions.create`.

## Idempotency

Every write that the API deduplicates (`POST`, `PATCH` and `DELETE` operations that take `Idempotency-Key`) gets a
random key, and every retry of that call sends the same key, so a retry after a lost response cannot act twice.
Pass your own key to make a call safe to repeat across processes:

```python
opus.workspaces.create(
    external_id="customer-42",
    name="Blue Sky Cafe",
    request_options={"idempotency_key": "ws-customer-42"},
)
```

Within 24 hours, the same key with the same request replays the stored response (`idempotent_replayed` is true, see
below); the same key with a different request answers `422 idempotency_conflict`.

## Pagination

List methods return the first page, which you can iterate across every page:

```python
for delivery in opus.webhooks.deliveries.list(status="dead"):
    opus.webhooks.deliveries.redeliver(delivery.id)
```

Or work page by page:

```python
page = opus.audit.list(limit=100)
print(len(page.data), page.has_more, page.next_cursor)
while page.has_next_page():
    page = page.next_page()

for p in opus.requests.list(status="5xx").iter_pages():
    print(len(p.data))
```

With `AsyncOpus` the list call is awaited and the page is iterated with `async for`:

```python
async for delivery in await opus.webhooks.deliveries.list(status="dead"):
    await opus.webhooks.deliveries.redeliver(delivery.id)
```

Filters carry over to every page; cursors are opaque. `page.data` holds only the items of that page.

## Response headers

The object a method returns carries what the response's headers say in `api_response`; a page has it too:

```python
workspace = opus.workspaces.create(external_id="customer-42", name="Blue Sky Cafe")
response = workspace.api_response
assert response is not None

print(response.request_id, response.idempotent_replayed, response.status_code, response.api_version)
if response.rate_limit is not None:
    print(response.rate_limit.limit, response.rate_limit.remaining, response.rate_limit.reset)
print(response.headers["x-request-id"], response.http_response)
```

`rate_limit` is `None` when the response has no rate limit headers. Objects nested in a result, the items of a
page and models you build yourself have `api_response` set to `None`.

## Webhooks

Opus signs every delivery twice, and either signature is enough:

- `Opus-Signature: t=<unix seconds>,v1=<hex>`: an HMAC-SHA256 under the endpoint's secret (`whsec_...`) of
  `<t>.<raw body>`.
- [Standard Webhooks](https://www.standardwebhooks.com): `webhook-id`, `webhook-timestamp` and
  `webhook-signature: v1,<base64>`, so any Standard Webhooks library verifies an Opus delivery too.

`unwrap` checks the signature in constant time and that its timestamp is within 5 minutes (`tolerance_seconds`),
and returns the event. Always pass the **raw** body: a parsed and re-serialised body does not verify. `unwrap` and
`verify` do no I/O, so they are plain (not awaited) methods on both clients.

```python
from opus import Opus, WebhookVerificationError

opus = Opus()  # reads OPUS_API_KEY and OPUS_WEBHOOK_SECRET

try:
    event = opus.webhooks.unwrap(raw_body, headers)
except WebhookVerificationError:
    ...  # answer 400
```

Flask: `opus.webhooks.unwrap(request.get_data(), request.headers)`. Django:
`opus.webhooks.unwrap(request.body, request.headers)`. A receiver that never calls the API needs no key:
`unwrap_webhook(raw_body, headers, secret)` and `verify_webhook(raw_body, headers, secret)` are standalone
functions.

### Typed events

`unwrap` returns the model of the event's `type`, generated from the API description: `MessageReceivedEvent`,
`PostFailedEvent`, `SmsMessageDeliveredEvent` and so on (`opus.types`, one per type; `opus.EVENT_TYPES` lists the
types). `event.data.object` is the resource the event is about. Tell events apart with `match` or `isinstance`:

```python
from opus import Event, UnknownEvent
from opus.types import AccountNeedsReconnectEvent, MessageReceivedEvent, SmsMessageDeliveredEvent


def handle(event: Event) -> None:
    match event:
        case MessageReceivedEvent():
            print(event.data.object.text, event.data.conversation.id)  # a Message and its Conversation
        case AccountNeedsReconnectEvent():
            print(event.data.object.id, event.data.reason)  # an Account
        case SmsMessageDeliveredEvent():
            print(event.data.object.id)  # an SmsMessage
        case UnknownEvent():
            pass  # a type newer than this SDK: event.type, and event.data as plain data
        case _:
            pass  # known types you do not handle
```

The API may add event types within a version. `unwrap` does not reject such an event: it returns an
`UnknownEvent`. A verified event of a known type that does not fit its model raises `OpusError` (not
`WebhookVerificationError`): the SDK is older than the event, upgrade it.

### Rotating a secret

`opus.webhooks.endpoints.rotate_secret(id, overlap_seconds=...)` returns the new secret once; until the overlap
ends (one day by default) Opus signs every delivery with both secrets. Pass both wherever a secret goes, and a
delivery signed with either one verifies:

```python
event = opus.webhooks.unwrap(raw_body, headers, [new_secret, old_secret])
```

`OPUS_WEBHOOK_SECRET` takes the same as a comma-separated list: `OPUS_WEBHOOK_SECRET=whsec_new,whsec_old`.

### FastAPI

`opus.fastapi.webhook_event()` is a dependency that reads the raw body, verifies it and gives the route the typed
event. A request that does not verify answers `400` and the route does not run; a body over 5 MB
(`max_body_bytes`) answers `413` before anything is verified, by its `Content-Length` or as soon as the bytes read
pass the cap. FastAPI is not a dependency of the SDK: install it yourself, or `opus-sdk[fastapi]`.

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from opus import Event
from opus.fastapi import webhook_event
from opus.types import MessageReceivedEvent

app = FastAPI()
opus_event = webhook_event()  # the secret comes from OPUS_WEBHOOK_SECRET; or webhook_event([new, old])


@app.post("/hooks/opus", status_code=204)
async def opus_webhook(event: Annotated[Event, Depends(opus_event)]) -> None:
    if isinstance(event, MessageReceivedEvent):
        await enqueue(event.data.object)
```

The dependency reads the request stream itself, so the route must not also declare a body parameter. An
exception raised by the route is not caught: FastAPI answers 500 and Opus retries the delivery.

### Receiving well

Deliveries are at least once and in no particular order: dedupe on `event.id`, and read `opus.events.list()` when
order matters. Answer with a 2xx within 10 seconds and do slow work afterwards.

## Agent toolkit

`opus.toolkit` gives an AI agent the Opus API as tools: the same catalogue the Opus MCP server serves (each tool is
an OpenAPI operation with an `x-opus-tool` block), run through this client. Nothing in the toolkit matters for
safety: every call goes to the API with your key, and the API enforces the scope, workspace, accounts, caps,
handoff and kill switch.

```python
from opus import AsyncOpus
from opus.toolkit import AsyncToolkit

opus = AsyncOpus("opus_test_...")  # an agent key (kind: agent) to start
toolkit = await AsyncToolkit.for_key(opus, mode="suggest")

[tool.name for tool in toolkit.tools]  # what this key may call
result = await toolkit.call("get_conversation_context", {"conversation_id": "conv_..."})
result.data if result.ok else result.error["code"]
result.text  # what the model reads
```

`Toolkit` is the same over the sync `Opus` client.

| Option | What it does |
|---|---|
| `include`, `exclude` | Only these tools, or never these (names of `TOOL_NAMES`; an unknown name raises `ValueError`) |
| `read_only=True` | Only the tools that change nothing |
| `mode="suggest"` | `send_message` stores a draft (`mode: suggest` fixed, not offered to the model) and the tools that send at once without a draft (`reply_to_comment`, `send_sms`, `send_otp`) are left out |
| `Toolkit.for_key(opus, ...)` | Reads `GET /v1/me` once and keeps the tools the key may call, as the MCP server lists them: its scopes (legacy scopes expanded), its workspace and account restrictions (account inputs list the key's accounts), its publish mode; a `message_mode: suggest` key gets suggest mode |
| `Toolkit(opus, ...)` | The same without a request: filtered by the options alone |

A call never raises for an API or network error: the `ToolResult` has `ok`, `text` and either `data` (and
`untrusted`) or `error` with the API's `code`, `hint`, `doc_url`, `retryable` and `details` (or `invalid_input`,
`api_unreachable`, `unknown_tool` of the toolkit itself), so the model can correct itself. What end users wrote
comes wrapped in `{"untrusted_content": ...}` and `text` starts with a note to treat it as data, exactly as the MCP
server answers. A read, or a write with an idempotency key, is retried like any SDK call; a write without one
(`verify_otp`) is sent once.

### Framework adapters

| Module | Extra | Framework (checked against) | Gives |
|---|---|---|---|
| `opus.toolkit.openai_agents` | `opus-sdk[openai-agents]` | OpenAI Agents SDK, `openai-agents` (0.24.0) | `openai_agents_tools(toolkit)`: `FunctionTool`s with `strict_json_schema=False` (the catalogue has optional inputs); a sync toolkit runs in a worker thread |
| `opus.toolkit.langchain` | `opus-sdk[langchain]` | LangChain, `langchain-core` (1.7.3) | `langchain_tools(toolkit)`: `StructuredTool`s; a sync toolkit's tools `invoke`, an async toolkit's `ainvoke` |

```python
from agents import Agent, Runner
from opus.toolkit.openai_agents import openai_agents_tools

agent = Agent(name="Support", instructions="...", tools=openai_agents_tools(toolkit))
result = await Runner.run(agent, "Draft answers to the open conversations of the last hour.")
```

The catalogue (`TOOL_DEFINITIONS`: name, description, input JSON schema, MCP hints, scope, operation, untrusted
paths) is generated from the MCP server's own (`scripts/generate_tools.py` runs `go run ./cmd/mcp -tools`); a test
fails when it is stale or differs from the TypeScript SDK's.

## Operations not covered yet

`opus.request()` and `opus.request_list()` call any operation with the client's authentication, version header,
retries, idempotency keys and errors, for operations added to the API after this SDK was generated:

```python
result = opus.request("POST", "/some/new-operation", body={"name": "value"})  # parsed JSON
page = opus.request_list("/some/new-list", query={"limit": 20})  # items are OpusModel
```

## Versioning

The API is versioned by date. This SDK sends the version it was generated against in `Opus-Version` on every request,
so its models always match what the API returns, whatever your organization's default version is.

| SDK | API version (`Opus-Version`) |
|---|---|
| 0.2.x | `2026-12-01` |
| 0.1.x | `2026-12-01` |

The SDK follows semantic versioning on its own schedule:

- **Patch**: fixes.
- **Minor**: new resources, methods, parameters and fields; new enum values and error codes. Within an API version
  the API only adds, so your code keeps working.
- **Major**: a new pinned API version that changes or removes something, or a breaking change to the SDK itself.
  The changelog lists what changed and how to move.

While the version is 0.x, minor releases may still change the SDK's own interface. Each release is in
[`CHANGELOG.md`](https://github.com/usukhv/opus-python/blob/main/CHANGELOG.md); a release that moves to a new API version adds a row to the table above.

`opus.SDK_VERSION` and `opus.API_VERSION` are exported. Each request also sends
`Opus-Client: opus-sdk-python/<version>`.

## Requirements

Python 3.10 or later. `httpx` 0.27 or later, `pydantic` 2.7 or later. The package ships type information
(`py.typed`); keyword arguments are checked by mypy and pyright.

## Starter

`examples/fastapi` in this repository is a FastAPI app that receives webhooks with `opus.fastapi` and answers
every message of a simulated person in test mode, with an offline smoke test; `examples/inbound-agent-python`
answers with a model (or hands the conversation to a person). See
[`examples/README.md`](https://github.com/usukhv/opus-python/blob/main/examples/README.md).

## Development

In the package's directory (the root of the public repository; `sdks/python` in Opus's main repository):

```sh
uv sync                                 # Python 3.10 (.python-version) and the pinned tools
uv run python scripts/generate.py       # regenerate src/opus/_generated/ from the OpenAPI document
uv run python scripts/generate_tools.py # regenerate src/opus/_generated/tools.py from `mcp -tools`
uv run python scripts/unasync.py        # regenerate src/opus/_sync/ from src/opus/_async/
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest && uv build
```

How the package is put together:

| Path | What | Written by |
|---|---|---|
| `src/opus/_generated/models.py` | pydantic models of the responses | `scripts/generate.py` (datamodel-code-generator) |
| `src/opus/_generated/params.py` | TypedDicts of request bodies and query parameters | `scripts/generate.py` |
| `src/opus/_generated/operations.py` | method, path, idempotency and pagination per operation; the API version | `scripts/generate.py` |
| `src/opus/_generated/events.py` | the model of each event type and their union | `scripts/generate.py` |
| `src/opus/_generated/tools.py` | the agent tool catalogue and the scope expansion | `scripts/generate_tools.py`, from `mcp -tools` |
| `src/opus/toolkit/`, `_toolcore.py`, `_toolselect.py`, `_tool_spec.py`, `_async/toolkit.py` | the agent toolkit and its adapters | hand |
| `src/opus/_async/` | transport, pagination, polling, the namespaces and `AsyncOpus` | hand |
| `src/opus/_sync/` | the same for `Opus` | `scripts/unasync.py`, from `_async/` |
| `src/opus/errors.py`, `webhooks.py`, `_events.py`, `fastapi.py`, `types.py`, `_base.py`, `_retry.py` | errors, signatures, event parsing, the FastAPI dependency, type names, shared request logic | hand |

Only write code in `_async/`; never edit `_sync/` or `_generated/`. The test suite fails when either is stale
(against `_async/`, and against the OpenAPI document). The generator keeps the same tags as the TypeScript SDK
(`INCLUDED_TAGS`); add a tag in both. In the public repository the generators read `openapi/openapi.json` and
`openapi/tools.json`; in Opus's main repository they bundle them from the API's source with Go.
`OPUS_OPENAPI_FILE` and `OPUS_TOOLS_FILE` point them at other copies.

A read-only smoke test against a running API runs when both variables are set:

```sh
OPUS_SDK_LIVE_KEY=opus_live_... OPUS_SDK_LIVE_BASE_URL=https://api.opus.mn/v1 uv run pytest tests/test_live.py
```

## License

MIT
