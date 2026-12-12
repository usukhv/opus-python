"""The event log and the analytics rollups."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ..._events import parse_event
from ...types import (
    AnalyticsAutomationBucketList,
    AnalyticsAutomationsParams,
    AnalyticsBroadcastBucketList,
    AnalyticsBroadcastsParams,
    AnalyticsMessageBucketList,
    AnalyticsMessagesParams,
    AnalyticsOutcomeBucketList,
    AnalyticsOutcomesParams,
    AnalyticsProtocolBucketList,
    AnalyticsProtocolsParams,
    AnalyticsRequestBucketList,
    AnalyticsRequestsParams,
    AnalyticsSummary,
    AnalyticsSummaryParams,
    AnalyticsWebhookEndpointTotalsList,
    AnalyticsWebhooksParams,
    Event,
    EventListParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncEvents(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EventListParams]
    ) -> AsyncPage[Event]:
        """Pages the organization's event log, oldest first; each item is the model of its event type.

        The last page still carries `next_cursor`: iteration stops there (`has_more` is false); keep the cursor
        and pass it as `cursor` later to read only newer events. A cursor older than 30 days answers 410
        `cursor_expired`. With `order="desc"` the log is read newest first and the last page has no cursor;
        `since` keeps the events from a time on.
        """
        return await self._page_with("listEvents", parse_event, query=params, request_options=request_options)

    async def retrieve(self, event_id: str, /, *, request_options: RequestOptions | None = None) -> Event:
        """One event by its `evt_` id, readable for 90 days."""
        return await self._call_with("getEvent", parse_event, path={"id": event_id}, request_options=request_options)


class AsyncAnalytics(AsyncAPIResource):
    """Hourly and daily rollups of the organization's own traffic.

    Every method takes `since`, `until` and `granularity` (`hour` or `day`) and answers in one page; the answer
    says how far the rollups reach (`rolled_up_until`).
    """

    async def summary(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsSummaryParams]
    ) -> AnalyticsSummary:
        """The totals of a range: requests with latency and top error codes, messages, webhook deliveries.

        With `api_key_id` the requests and their error codes are those of one key; messages and deliveries are not.
        """
        return await self._call("getAnalyticsSummary", AnalyticsSummary, query=params, request_options=request_options)

    async def requests(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsRequestsParams]
    ) -> AnalyticsRequestBucketList:
        """API requests per bucket, by status class with latency; filter by key or workspace.

        `group_by` lists each bucket once per `api_key` or per `error_code` (then only failed requests count).
        """
        return await self._call(
            "listAnalyticsRequests", AnalyticsRequestBucketList, query=params, request_options=request_options
        )

    async def messages(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsMessagesParams]
    ) -> AnalyticsMessageBucketList:
        """Messages per bucket, inbound and outbound by status; filter by channel or workspace."""
        return await self._call(
            "listAnalyticsMessages", AnalyticsMessageBucketList, query=params, request_options=request_options
        )

    async def webhooks(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsWebhooksParams]
    ) -> AnalyticsWebhookEndpointTotalsList:
        """The delivery totals of every webhook endpoint over the range, one entry per endpoint with deliveries."""
        return await self._call(
            "listAnalyticsWebhooks", AnalyticsWebhookEndpointTotalsList, query=params, request_options=request_options
        )

    async def automations(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsAutomationsParams]
    ) -> AnalyticsAutomationBucketList:
        """Automation rule runs per bucket: matched, skipped by reason, messages queued, failed actions.

        `automation_id` keeps one rule; `group_by="automation"` gives each rule its own buckets.
        """
        return await self._call(
            "listAnalyticsAutomations", AnalyticsAutomationBucketList, query=params, request_options=request_options
        )

    async def broadcasts(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsBroadcastsParams]
    ) -> AnalyticsBroadcastBucketList:
        """Broadcast recipients per bucket: queued, skipped by reason, failed by code, messages by status.

        `broadcast_id` keeps one broadcast, `channel` one channel; `group_by="broadcast"` gives each broadcast its
        own buckets.
        """
        return await self._call(
            "listAnalyticsBroadcasts", AnalyticsBroadcastBucketList, query=params, request_options=request_options
        )

    async def outcomes(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsOutcomesParams]
    ) -> AnalyticsOutcomeBucketList:
        """Conversation outcomes per bucket: resolved and handed off by who, abandoned, reopened, their rates and
        the resolutions' cost per currency."""
        return await self._call(
            "listAnalyticsOutcomes", AnalyticsOutcomeBucketList, query=params, request_options=request_options
        )

    async def protocols(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AnalyticsProtocolsParams]
    ) -> AnalyticsProtocolBucketList:
        """Requests per bucket and protocol (`rest`, `mcp`, `graphql`; `sse` and `websocket` per connection)."""
        return await self._call(
            "listAnalyticsProtocols", AnalyticsProtocolBucketList, query=params, request_options=request_options
        )
