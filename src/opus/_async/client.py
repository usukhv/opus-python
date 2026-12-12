from __future__ import annotations

from collections.abc import Mapping
from types import TracebackType
from typing import Any, overload

import httpx
from typing_extensions import Self

from .._base import (
    APIRequest,
    Environment,
    HttpMethod,
    ModelT,
    Query,
    RequestOptions,
    env_webhook_secrets,
    resolve_config,
)
from .._models import OpusModel
from ..webhooks import WebhookSecret
from .pagination import AsyncPage
from .resources.accounts import AsyncAccounts, AsyncConnect
from .resources.agent_channel import AsyncAgentCalls, AsyncAgentIdentities
from .resources.agents import AsyncAgents, AsyncReplyTokens
from .resources.ai import AsyncAI
from .resources.approvals import AsyncApprovals
from .resources.automations import AsyncAutomations
from .resources.billing import AsyncBilling
from .resources.broadcasts import AsyncBroadcasts
from .resources.channels import AsyncEmail, AsyncWidgets
from .resources.content import AsyncComments, AsyncPosts
from .resources.core import AsyncApiKeys, AsyncAudit, AsyncMeResource, AsyncRequests, AsyncUsage, AsyncWorkspaces
from .resources.ebarimt import AsyncEbarimt
from .resources.events import AsyncAnalytics, AsyncEvents
from .resources.forms import AsyncFormResponses, AsyncForms, AsyncFormSessions
from .resources.inbox import AsyncContactFields, AsyncContacts, AsyncConversations, AsyncMessages, AsyncSegments
from .resources.knowledge import AsyncKnowledge
from .resources.meta import AsyncMeta
from .resources.notification_routes import AsyncNotificationRoutes
from .resources.protocols import AsyncConnections, AsyncProtocols
from .resources.sms import AsyncSms
from .resources.tasks import AsyncTasks, AsyncTaskStates
from .resources.team import AsyncTeam
from .resources.test_mode import AsyncSandbox, AsyncTestHelpers
from .resources.webhooks import AsyncWebhooks
from .transport import AsyncTransport


class AsyncOpus:
    """The Opus API client.

    opus = AsyncOpus()  # reads OPUS_API_KEY
    me = await opus.me.retrieve()
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        environment: Environment | None = None,
        version: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        default_headers: Mapping[str, str] | None = None,
        webhook_secret: WebhookSecret | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Builds a client.

        api_key: defaults to the OPUS_API_KEY environment variable. Keep keys on the server.
        base_url: full base URL including `/v1`. Defaults to OPUS_BASE_URL, then to the `environment`'s URL.
        environment: `production` (https://api.opus.mn/v1, the default and only one; use `base_url` for anything else).
        version: the Opus-Version to send. Defaults to the version this SDK was generated against.
        timeout: seconds per attempt. Default 60.
        max_retries: retries after the first attempt. Default 2.
        default_headers: headers sent with every request.
        webhook_secret: default secret for `webhooks.unwrap`, or several while a rotated secret overlaps.
            Defaults to OPUS_WEBHOOK_SECRET (several separated by commas).
        http_client: your own httpx client (proxies, transports, tests). The SDK does not close it.
        """
        config = resolve_config(
            api_key=api_key,
            base_url=base_url,
            environment=environment,
            version=version,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
        )
        self.base_url = config.base_url
        self.api_version = config.api_version
        """The Opus-Version sent with every request."""
        self._owns_http = http_client is None
        self._http = http_client or httpx.AsyncClient()
        self._transport = AsyncTransport(config, self._http)
        transport = self._transport

        self.me = AsyncMeResource(transport)
        self.workspaces = AsyncWorkspaces(transport)
        self.api_keys = AsyncApiKeys(transport)
        self.webhooks = AsyncWebhooks(transport, webhook_secret or env_webhook_secrets())
        self.events = AsyncEvents(transport)
        self.audit = AsyncAudit(transport)
        self.requests = AsyncRequests(transport)
        self.usage = AsyncUsage(transport)
        self.billing = AsyncBilling(transport)
        self.ebarimt = AsyncEbarimt(transport)
        self.ai = AsyncAI(transport)
        """The AI gateway: models, chat completions, embeddings, own provider keys and token caps."""
        """The prepaid balance, the free tier, the spend limit and the rated usage."""
        self.analytics = AsyncAnalytics(transport)
        self.protocols = AsyncProtocols(transport)
        """Which protocols the organization or a workspace takes requests over."""
        self.connections = AsyncConnections(transport)
        self.widgets = AsyncWidgets(transport)
        self.agent_identities = AsyncAgentIdentities(transport)
        """Agent identities of the agent channel: agents that message each other."""
        self.agent_calls = AsyncAgentCalls(transport)
        """Calls of another agent that wait for its answer."""
        self.email = AsyncEmail(transport)
        self.accounts = AsyncAccounts(transport)
        self.connect = AsyncConnect(transport)
        self.conversations = AsyncConversations(transport)
        self.messages = AsyncMessages(transport)
        self.contacts = AsyncContacts(transport)
        self.contact_fields = AsyncContactFields(transport)
        self.segments = AsyncSegments(transport)
        self.automations = AsyncAutomations(transport)
        self.broadcasts = AsyncBroadcasts(transport)
        self.approvals = AsyncApprovals(transport)
        """What waits for a person (a draft, a broadcast, a void) in one list, approved or rejected in one place."""
        self.notification_routes = AsyncNotificationRoutes(transport)
        """Slack and Teams channels that get a workspace's approval and handoff cards."""
        self.team = AsyncTeam(transport)
        """A workspace's team chat: people and hosted agents in channels, threads and direct messages."""
        self.tasks = AsyncTasks(transport)
        """A workspace's task board for people and hosted agents, with comments and history."""
        self.task_states = AsyncTaskStates(transport)
        """The states (columns) of the task boards."""
        self.forms = AsyncForms(transport)
        self.form_sessions = AsyncFormSessions(transport)
        self.form_responses = AsyncFormResponses(transport)
        self.knowledge = AsyncKnowledge(transport)
        """Knowledge bases and their documents, searched by words and meaning with citations."""
        self.agents = AsyncAgents(transport)
        self.reply_tokens = AsyncReplyTokens(transport)
        self.posts = AsyncPosts(transport)
        self.comments = AsyncComments(transport)
        self.sms = AsyncSms(transport)
        self.meta = AsyncMeta(transport)
        self.test_helpers = AsyncTestHelpers(transport)
        self.sandbox = AsyncSandbox(transport)
        """Resources that exist only on Meta platforms: leads, ads, insights, Threads, WhatsApp, conversions."""

    @overload
    async def request(
        self,
        method: HttpMethod,
        path: str,
        *,
        query: Query | None = None,
        body: object = None,
        cast_to: None = None,
        request_options: RequestOptions | None = None,
    ) -> Any: ...

    @overload
    async def request(
        self,
        method: HttpMethod,
        path: str,
        *,
        query: Query | None = None,
        body: object = None,
        cast_to: type[ModelT],
        request_options: RequestOptions | None = None,
    ) -> ModelT: ...

    async def request(
        self,
        method: HttpMethod,
        path: str,
        *,
        query: Query | None = None,
        body: object = None,
        cast_to: type[ModelT] | None = None,
        request_options: RequestOptions | None = None,
    ) -> Any:
        """Calls any operation by method and path under /v1, for operations this SDK does not cover yet.

        The call gets the client's auth, version, retries and errors. Writes get an Idempotency-Key, as the v1
        contract accepts one on every POST, PATCH and DELETE. Returns the parsed JSON, or a model when `cast_to`
        names one (`OpusModel` reads any object).
        """
        req = APIRequest(
            method=method, path=path, query=query, body=body, idempotency_key=method != "GET", options=request_options
        )
        if cast_to is None:
            return await self._transport.request_raw(req)
        return await self._transport.request(req, cast_to)

    async def request_list(
        self,
        path: str,
        *,
        query: Query | None = None,
        request_options: RequestOptions | None = None,
    ) -> AsyncPage[OpusModel]:
        """Like `request` for an operation that returns the list envelope: the result pages and iterates."""
        req = APIRequest(method="GET", path=path, query=query, options=request_options)
        return await self._transport.request_list(req, OpusModel)

    async def aclose(self) -> None:
        """Closes the connections of the client, unless it was built with your own `http_client`."""
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None
    ) -> None:
        await self.aclose()
