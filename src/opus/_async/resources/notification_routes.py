"""Notification routes: a Slack or Teams channel that gets a workspace's approval and handoff cards."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    NotificationRoute,
    NotificationRouteCreateParams,
    NotificationRouteListParams,
    NotificationRouteUpdateParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncNotificationRoutes(AsyncAPIResource):
    """Slack and Teams channels that get a workspace's approval cards (Approve, Edit, Reject) and handoff cards."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[NotificationRouteCreateParams]
    ) -> NotificationRoute:
        """Sends a workspace's cards to a channel of one of its own Slack or Teams accounts: `channel_ref` is a Slack
        (`C...`) or Teams (`19:...@thread.tacv2`) channel id; `agent_ids` keeps only those hosted agents' approvals."""
        return await self._call(
            "createNotificationRoute", NotificationRoute, body=params, request_options=request_options
        )

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[NotificationRouteListParams]
    ) -> AsyncPage[NotificationRoute]:
        """Pages the routes the key sees, newest first; filter by `workspace_id` and `account_id`."""
        return await self._page(
            "listNotificationRoutes", NotificationRoute, query=params, request_options=request_options
        )

    async def retrieve(self, route_id: str, /, *, request_options: RequestOptions | None = None) -> NotificationRoute:
        return await self._call(
            "getNotificationRoute", NotificationRoute, path={"id": route_id}, request_options=request_options
        )

    async def update(
        self,
        route_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[NotificationRouteUpdateParams],
    ) -> NotificationRoute:
        """Changes the channel, the kinds or the agent filter (`agent_ids=None` drops it); a route keeps its
        account."""
        return await self._call(
            "updateNotificationRoute",
            NotificationRoute,
            path={"id": route_id},
            body=params,
            request_options=request_options,
        )

    async def delete(self, route_id: str, /, *, request_options: RequestOptions | None = None) -> NotificationRoute:
        """Stops new cards to the channel; cards it posted stay and are still updated after a decision."""
        return await self._call(
            "deleteNotificationRoute", NotificationRoute, path={"id": route_id}, request_options=request_options
        )
