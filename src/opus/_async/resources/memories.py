"""Agent memory: what a hosted agent or a workspace remembers, proposed by agents and decided by people."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    AgentMemory,
    AgentMemoryCreateParams,
    AgentMemoryDecideParams,
    AgentMemoryListParams,
    AgentMemoryUpdateParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncAgentMemories(AsyncAPIResource):
    """Memories of the hosted agents and workspaces. There is no automatic learning: an agent key only proposes,
    and a proposal enters no prompt until a person activates or pins it with `decide`."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AgentMemoryCreateParams]
    ) -> AgentMemory:
        """Proposes a memory (`status` `proposed`) for a person to review; a person's key with `agents:write` may
        write it `active` or `pinned` at once. Scope `agent` (the default) is one hosted agent's, `workspace` every
        agent's."""
        return await self._call("createAgentMemory", AgentMemory, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AgentMemoryListParams]
    ) -> AsyncPage[AgentMemory]:
        """Pages the memories the key sees, newest first; `status="proposed"` is the review queue."""
        return await self._page("listAgentMemories", AgentMemory, query=params, request_options=request_options)

    async def retrieve(self, memory_id: str, /, *, request_options: RequestOptions | None = None) -> AgentMemory:
        """One memory (`mem_...`)."""
        return await self._call("getAgentMemory", AgentMemory, path={"id": memory_id}, request_options=request_options)

    async def update(
        self,
        memory_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentMemoryUpdateParams],
    ) -> AgentMemory:
        """A person changes the `body`, `trusted` or `expires_at` (`None` removes it) of a memory that is not
        rejected."""
        return await self._call(
            "updateAgentMemory", AgentMemory, path={"id": memory_id}, body=params, request_options=request_options
        )

    async def delete(self, memory_id: str, /, *, request_options: RequestOptions | None = None) -> AgentMemory:
        """A person deletes a memory; the answer has `status` `deleted`."""
        return await self._call(
            "deleteAgentMemory", AgentMemory, path={"id": memory_id}, request_options=request_options
        )

    async def decide(
        self,
        memory_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentMemoryDecideParams],
    ) -> AgentMemory:
        """A person decides: `activate`, `pin` (a standing rule) or `reject`, optionally with an edited `body`."""
        return await self._call(
            "decideAgentMemory", AgentMemory, path={"id": memory_id}, body=params, request_options=request_options
        )
