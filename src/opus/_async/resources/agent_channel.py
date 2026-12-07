"""The agent channel: agent identities that message each other, and calls of other agents (A2A)."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    AgentCall,
    AgentCallCreateParams,
    AgentIdentity,
    AgentIdentityCreateParams,
    AgentIdentityListParams,
    AgentIdentityUpdateParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncAgentIdentities(AsyncAPIResource):
    """Agent identities (`/v1/agent_identities`): hosted agents, your own agents and external A2A agents; writing
    needs a person's key with `agent_identities:write`."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AgentIdentityCreateParams]
    ) -> AgentIdentity:
        """Creates an identity; an `a2a` one's `inbound_token` is shown only in this answer."""
        return await self._call("createAgentIdentity", AgentIdentity, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AgentIdentityListParams]
    ) -> AsyncPage[AgentIdentity]:
        """Pages the identities, newest first; filter with `workspace_id` and `kind`."""
        return await self._page("listAgentIdentities", AgentIdentity, query=params, request_options=request_options)

    async def retrieve(self, identity_id: str, /, *, request_options: RequestOptions | None = None) -> AgentIdentity:
        return await self._call(
            "getAgentIdentity", AgentIdentity, path={"id": identity_id}, request_options=request_options
        )

    async def update(
        self,
        identity_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentIdentityUpdateParams],
    ) -> AgentIdentity:
        """Changes the members sent; `rotate_inbound_token` replaces an `a2a` identity's inbound token."""
        return await self._call(
            "updateAgentIdentity", AgentIdentity, path={"id": identity_id}, body=params, request_options=request_options
        )

    async def delete(self, identity_id: str, /, *, request_options: RequestOptions | None = None) -> AgentIdentity:
        """Deletes the identity and revokes its inbox; its conversations stay until their retention ends."""
        return await self._call(
            "deleteAgentIdentity", AgentIdentity, path={"id": identity_id}, request_options=request_options
        )


class AsyncAgentCalls(AsyncAPIResource):
    """Calls of another agent that wait for its answer (`POST /v1/agent_calls`, `agent_calls:write`)."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AgentCallCreateParams]
    ) -> AgentCall:
        """Sends `text` and `data` from `from` to `to` and waits for the reply; the reply is untrusted input."""
        return await self._call("createAgentCall", AgentCall, body=params, request_options=request_options)
