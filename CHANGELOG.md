# Changelog

All notable changes to `opus-sdk`, the Python SDK of the [Opus API](https://docs.opus.mn). Versions follow
[semantic versioning](https://semver.org) (written in their PEP 440 form on PyPI); the README's Versioning section
says what each part of a version means and which API version (`Opus-Version`) each release line sends.

## Unreleased

## 0.2.0 (2026-12-12)

- The `not_agent_manager` reason of `insufficient_scope`: a daily digest's `agent_id` names an agent the person neither
  manages nor oversees as an owner or admin.
- The `team_channel.member_removed` event model, and the `not_card_approver` error code (a decision card with an approver is
  decided only by that person, an owner or an admin).
- Team chat reactions and read markers (A5 T4): `opus.team.messages.add_reaction()` and `.remove_reaction()`
  (`POST /v1/team/messages/{id}/reactions`, `DELETE .../reactions/{name}`) and `opus.team.channels.mark_read()`
  (`POST /v1/team/channels/{id}/read`); team channel models carry `unread_count` and `last_read_at`, messages
  `reactions`, channel members `last_read_message_id`.
- Agent memory and daily digest (A5 T5): `opus.ai.memories` (`create`, `list`, `retrieve`, `update`, `delete`, `decide`;
  `/v1/ai/memories`, scope `memories:write`) and `opus.team.digest_subscriptions` (`create`, `list`, `retrieve`, `update`,
  `delete`; `/v1/team/digest_subscriptions`); events `memory.proposed`, `memory.decided`; a team message's author may be
  `system`.
- AI employees (A5 T2): `opus.team.messages.choose` picks an option of an agent's decision card, `opus.ai.agents.employ()` pauses,
  resumes or dismisses an agent; hosted agent models carry the persona, `employment` and `manager_user_id`.
- `opus.approvals` (`list`, `retrieve`, `approve`, `reject`): what waits for a person (an agent's draft, a
  broadcast, an e-barimt void) in one list, and `opus.ai.agents.approval_stats()` for a hosted agent's approval settings. Models follow
  the current API: `approval` on hosted agents, `signals` on agent runs, the `check` step and the `approval.requested`
  and `approval.resolved` events.
- `opus.team` (team chat: `members.list`, `channels.create/list/retrieve/update/list_members/add_member/remove_member`,
  `messages.create/list/retrieve/update/delete/list_replies`, `mentions.list`), `opus.tasks`
  (`create`, `list`, `retrieve`, `update`, `delete`, `merge`, `list_comments`, `add_comment`, `list_activity`) with
  `opus.task_states` (`list`, `create`, `update`, `delete`), and `opus.notification_routes` (Slack and Teams channels
  for approval and handoff cards).
- Hosted agent schedules and suggestions: `opus.ai.agents.create_schedule()`, `.list_schedules()`,
  `.list_suggestions()`, `opus.ai.agent_schedules` (`retrieve`, `update`, `delete`) and `opus.ai.agent_suggestions`
  (`retrieve`, `accept`, `dismiss`); contact notes (`opus.contacts.list_notes()`, `.create_note()`, `.delete_note()`)
  and `opus.contacts.delete()`. Models follow the current API: the approval kind `agent_action`, the `team_message.*`,
  `mention.created`, `task.*`, `task_comment.created` and `contact.deleted` events.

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
