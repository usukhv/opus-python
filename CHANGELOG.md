# Changelog

All notable changes to `opus-sdk`, the Python SDK of the [Opus API](https://docs.opus.mn). Versions follow
[semantic versioning](https://semver.org) (written in their PEP 440 form on PyPI); the README's Versioning section
says what each part of a version means and which API version (`Opus-Version`) each release line sends.

## Unreleased

## 0.1.1 (2026-12-07)

- First release on PyPI: 0.1.0 was tagged while PyPI uploads were disabled and was never uploaded.
- Models follow the current API: `auto_recharge.max_threshold` in `GET /v1/pricing`, the `x`, `linkedin`, `google`,
  `microsoft` and `dropbox` providers and channels, file and calendar events, hosted agent evals and the
  `conversation_not_started` error code.

## 0.1.0 (2026-12-07)

First public release, a preview (0.x): the SDK's own interface may still change in a minor release, which says so
here.

- `Opus` (sync) and `AsyncOpus` (asyncio) clients for API version `2026-12-01`, generated from the Opus OpenAPI
  document, with pydantic v2 models and typed keyword arguments: the platform core (the calling key, workspaces,
  API keys, webhooks, the event log, the audit log, the request log, usage, billing and analytics) and the domain
  resources (accounts, connect sessions, conversations, messages, contacts, posts, comments, SMS,
  email, automations, broadcasts, forms, knowledge bases, the AI gateway, hosted agents, e-barimt receipts and the
  Meta resources).
- Retries with backoff, an automatic `Idempotency-Key` on every write, cursor pagination, typed errors with the
  API's fix hints, and `opus.request()` for operations newer than the SDK.
- Webhook toolkit: Standard Webhooks and `Opus-Signature` verification with secret rotation, typed events, and a
  FastAPI dependency (`opus.fastapi`, extra `fastapi`).
- Test mode helpers for `opus_test_` keys.
- Agent toolkit (`opus.toolkit`) with the Opus MCP server's tool catalogue, and adapters for OpenAI Agents (extra
  `openai-agents`) and LangChain (extra `langchain`).
- Python 3.10 or later; ships type information (`py.typed`).
