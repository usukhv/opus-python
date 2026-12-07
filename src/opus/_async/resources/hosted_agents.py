"""Hosted agents: agents defined as data that Opus runs on messages, comments and leads, and their runs."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    AgentEval,
    AgentEvalCreateParams,
    AgentEvalListParams,
    AgentEvalRun,
    AgentEvalRunListParams,
    AgentRun,
    AgentRunListParams,
    HostedAgent,
    HostedAgentCreateParams,
    HostedAgentListParams,
    HostedAgentUpdateParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncHostedAgents(AsyncAPIResource):
    """Hosted agents (`/v1/ai/agents`); creating, changing and deleting one needs a person's key with
    `agents:write`."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[HostedAgentCreateParams]
    ) -> HostedAgent:
        """Creates an agent: `mode` suggest drafts replies a person approves, auto sends them."""
        return await self._call("createHostedAgent", HostedAgent, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[HostedAgentListParams]
    ) -> AsyncPage[HostedAgent]:
        """Pages the agents, newest first; filter with `workspace_id` and `status`."""
        return await self._page("listHostedAgents", HostedAgent, query=params, request_options=request_options)

    async def retrieve(self, agent_id: str, /, *, request_options: RequestOptions | None = None) -> HostedAgent:
        return await self._call("getHostedAgent", HostedAgent, path={"id": agent_id}, request_options=request_options)

    async def update(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[HostedAgentUpdateParams],
    ) -> HostedAgent:
        """Changes the members sent; the objects merge over their current value."""
        return await self._call(
            "updateHostedAgent", HostedAgent, path={"id": agent_id}, body=params, request_options=request_options
        )

    async def delete(self, agent_id: str, /, *, request_options: RequestOptions | None = None) -> HostedAgent:
        """Deletes the agent and revokes its key; its runs stay until their retention ends."""
        return await self._call(
            "deleteHostedAgent", HostedAgent, path={"id": agent_id}, request_options=request_options
        )

    async def list_runs(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentRunListParams],
    ) -> AsyncPage[AgentRun]:
        """Pages the agent's runs, newest first, without their steps."""
        return await self._page(
            "listHostedAgentRuns", AgentRun, path={"id": agent_id}, query=params, request_options=request_options
        )

    async def create_eval(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentEvalCreateParams],
    ) -> AgentEval:
        """Stores an eval set of the agent: test questions with what each answer must do."""
        return await self._call(
            "createAgentEval", AgentEval, path={"id": agent_id}, body=params, request_options=request_options
        )

    async def list_evals(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentEvalListParams],
    ) -> AsyncPage[AgentEval]:
        """Pages the agent's eval sets, newest first."""
        return await self._page(
            "listAgentEvals", AgentEval, path={"id": agent_id}, query=params, request_options=request_options
        )


class AsyncAgentRuns(AsyncAPIResource):
    """The runs of the hosted agents, with their steps."""

    async def retrieve(self, run_id: str, /, *, request_options: RequestOptions | None = None) -> AgentRun:
        return await self._call("getHostedAgentRun", AgentRun, path={"id": run_id}, request_options=request_options)


class AsyncAgentEvals(AsyncAPIResource):
    """The eval sets of the hosted agents and their runs."""

    async def retrieve(self, eval_id: str, /, *, request_options: RequestOptions | None = None) -> AgentEval:
        return await self._call("getAgentEval", AgentEval, path={"id": eval_id}, request_options=request_options)

    async def delete(self, eval_id: str, /, *, request_options: RequestOptions | None = None) -> AgentEval:
        """Deletes the eval set with its runs."""
        return await self._call("deleteAgentEval", AgentEval, path={"id": eval_id}, request_options=request_options)

    async def run(self, eval_id: str, /, *, request_options: RequestOptions | None = None) -> AgentEvalRun:
        """Starts a run: every question answered once by the agent's model and graded (queued)."""
        return await self._call(
            "startAgentEvalRun", AgentEvalRun, path={"id": eval_id}, request_options=request_options
        )

    async def list_runs(
        self,
        eval_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentEvalRunListParams],
    ) -> AsyncPage[AgentEvalRun]:
        """Pages the set's runs, newest first, without their results."""
        return await self._page(
            "listAgentEvalRuns", AgentEvalRun, path={"id": eval_id}, query=params, request_options=request_options
        )


class AsyncAgentEvalRuns(AsyncAPIResource):
    """The runs of the eval sets, with each question's result."""

    async def retrieve(self, run_id: str, /, *, request_options: RequestOptions | None = None) -> AgentEvalRun:
        return await self._call("getAgentEvalRun", AgentEvalRun, path={"id": run_id}, request_options=request_options)
