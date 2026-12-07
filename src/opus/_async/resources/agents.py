"""Agent primitives that are not a conversation or a message: the organization's kill switch and reply tokens."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import AgentControls, AgentsPauseParams, ReplyToken, ReplyTokenCreateParams
from ._resource import AsyncAPIResource


class AsyncAgents(AsyncAPIResource):
    async def retrieve(self, *, request_options: RequestOptions | None = None) -> AgentControls:
        """Whether the organization's agents are paused, since when and why."""
        return await self._call("getAgentControls", AgentControls, request_options=request_options)

    async def pause(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AgentsPauseParams]
    ) -> AgentControls:
        """The kill switch: every key of kind `agent` (and its reply tokens) is refused on sends with
        `agents_paused` until `resume`. Organization keys of kind standard only."""
        return await self._call("pauseAgents", AgentControls, body=params, request_options=request_options)

    async def resume(self, *, request_options: RequestOptions | None = None) -> AgentControls:
        """Lets the agent keys send again."""
        return await self._call("resumeAgents", AgentControls, request_options=request_options)


class AsyncReplyTokens(AsyncAPIResource):
    async def create(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ReplyTokenCreateParams],
    ) -> ReplyToken:
        """Issues a token for one conversation (`expires_in` 60 to 86400 seconds, 3600 by default): it may only
        read that conversation, send to it and hand it off, and counts against the issuing key's caps. The
        answer is the only one that holds `token`."""
        return await self._call(
            "createReplyToken", ReplyToken, path={"id": conversation_id}, body=params, request_options=request_options
        )

    async def revoke(self, token_id: str, /, *, request_options: RequestOptions | None = None) -> ReplyToken:
        """Ends a reply token at once."""
        return await self._call("revokeReplyToken", ReplyToken, path={"id": token_id}, request_options=request_options)
