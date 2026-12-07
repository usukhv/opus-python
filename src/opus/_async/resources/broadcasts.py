"""Broadcasts: one message to an audience of contacts on one account, with a dry run and approval for agents."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Broadcast,
    BroadcastCreateParams,
    BroadcastDryRun,
    BroadcastListParams,
    BroadcastRecipient,
    BroadcastRecipientListParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncBroadcasts(AsyncAPIResource):
    """One message to an audience of contacts on one account, now or at `send_at`."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[BroadcastCreateParams]
    ) -> Broadcast:
        """Creates a broadcast to each contact of `audience` (a segment, tags, a filter or a list) on `account`.

        The server skips everyone a platform rule or a consent record excludes and never uses `human_agent`. A
        broadcast of an agent key waits for a person's approval (`pending_approval`).
        """
        return await self._call("createBroadcast", Broadcast, body=params, request_options=request_options)

    async def dry_run(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[BroadcastCreateParams]
    ) -> BroadcastDryRun:
        """Says what a broadcast with these parameters would do now, storing and sending nothing.

        The answer counts the contacts by decision (`eligible`, `opted_out`, `outside_window`, ...), with a sample
        and the cost in messages and SMS segments.
        """
        return await self._call("dryRunBroadcast", BroadcastDryRun, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[BroadcastListParams]
    ) -> AsyncPage[Broadcast]:
        """Pages the broadcasts, newest first, each with its counts; filter with `status`."""
        return await self._page("listBroadcasts", Broadcast, query=params, request_options=request_options)

    async def retrieve(self, broadcast_id: str, /, *, request_options: RequestOptions | None = None) -> Broadcast:
        return await self._call("getBroadcast", Broadcast, path={"id": broadcast_id}, request_options=request_options)

    async def list_recipients(
        self,
        broadcast_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[BroadcastRecipientListParams],
    ) -> AsyncPage[BroadcastRecipient]:
        """Pages the recipients of a started broadcast with each one's outcome and message status."""
        return await self._page(
            "listBroadcastRecipients",
            BroadcastRecipient,
            path={"id": broadcast_id},
            query=params,
            request_options=request_options,
        )

    async def cancel(self, broadcast_id: str, /, *, request_options: RequestOptions | None = None) -> Broadcast:
        """Stops a broadcast that has not ended: no pending recipient gets it any more."""
        return await self._call(
            "cancelBroadcast", Broadcast, path={"id": broadcast_id}, request_options=request_options
        )

    async def approve(self, broadcast_id: str, /, *, request_options: RequestOptions | None = None) -> Broadcast:
        """Schedules a broadcast that waits for approval; only a person's key approves, never its creator's."""
        return await self._call(
            "approveBroadcast", Broadcast, path={"id": broadcast_id}, request_options=request_options
        )
