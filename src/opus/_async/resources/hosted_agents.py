"""Hosted agents: agents defined as data that Opus runs on messages, comments and leads, and their runs."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    AgentApprovalStats,
    AgentApprovalStatsParams,
    AgentEval,
    AgentEvalCreateParams,
    AgentEvalListParams,
    AgentEvalRun,
    AgentEvalRunListParams,
    AgentRun,
    AgentRunListParams,
    AgentSchedule,
    AgentScheduleCreateParams,
    AgentScheduleListParams,
    AgentScheduleUpdateParams,
    AgentSuggestion,
    AgentSuggestionAcceptParams,
    AgentSuggestionListParams,
    HostedAgent,
    HostedAgentCreateParams,
    HostedAgentEmployParams,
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

    async def employ(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[HostedAgentEmployParams],
    ) -> HostedAgent:
        """Pauses, resumes or dismisses an AI employee; a dismissed agent stays dismissed."""
        return await self._call(
            "employHostedAgent", HostedAgent, path={"id": agent_id}, body=params, request_options=request_options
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

    async def approval_stats(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentApprovalStatsParams],
    ) -> AgentApprovalStats:
        """Counts P3's decisions per topic since `since` (30 days by default) and how many scored replies
        `threshold` would have sent."""
        return await self._call(
            "getHostedAgentApprovalStats",
            AgentApprovalStats,
            path={"id": agent_id},
            query=params,
            request_options=request_options,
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

    async def create_schedule(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentScheduleCreateParams],
    ) -> AgentSchedule:
        """Stores a schedule of an agent whose `triggers` hold `schedule`: a five field `cron` in an IANA `timezone`,
        the contacts each slot runs for (`target`) and the task each run carries (`prompt`). At most 20 per agent."""
        return await self._call(
            "createAgentSchedule", AgentSchedule, path={"id": agent_id}, body=params, request_options=request_options
        )

    async def list_schedules(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentScheduleListParams],
    ) -> AsyncPage[AgentSchedule]:
        """Pages the agent's schedules, newest first."""
        return await self._page(
            "listAgentSchedules", AgentSchedule, path={"id": agent_id}, query=params, request_options=request_options
        )

    async def list_suggestions(
        self,
        agent_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentSuggestionListParams],
    ) -> AsyncPage[AgentSuggestion]:
        """Pages the suggestions of the agent's daily review, newest first: `guidance`, `eval_case` and
        `knowledge_gap` from the drafts people edited or rejected; filter by `status`."""
        return await self._page(
            "listAgentSuggestions",
            AgentSuggestion,
            path={"id": agent_id},
            query=params,
            request_options=request_options,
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


class AsyncAgentSchedules(AsyncAPIResource):
    """The schedules of the hosted agents (`/v1/ai/agent_schedules`)."""

    async def retrieve(self, schedule_id: str, /, *, request_options: RequestOptions | None = None) -> AgentSchedule:
        return await self._call(
            "getAgentSchedule", AgentSchedule, path={"id": schedule_id}, request_options=request_options
        )

    async def update(
        self,
        schedule_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentScheduleUpdateParams],
    ) -> AgentSchedule:
        """Changes the members sent; a change sets the next slot from now (`enabled=False` clears it), `target` is
        replaced whole."""
        return await self._call(
            "updateAgentSchedule",
            AgentSchedule,
            path={"id": schedule_id},
            body=params,
            request_options=request_options,
        )

    async def delete(self, schedule_id: str, /, *, request_options: RequestOptions | None = None) -> AgentSchedule:
        """Deletes the schedule; its runs stay until their retention ends."""
        return await self._call(
            "deleteAgentSchedule", AgentSchedule, path={"id": schedule_id}, request_options=request_options
        )


class AsyncAgentSuggestions(AsyncAPIResource):
    """The suggestions of the hosted agents' daily review, accepted or dismissed."""

    async def retrieve(
        self, suggestion_id: str, /, *, request_options: RequestOptions | None = None
    ) -> AgentSuggestion:
        """One suggestion; an open `guidance` one with `instructions` before and after accepting it."""
        return await self._call(
            "getAgentSuggestion", AgentSuggestion, path={"id": suggestion_id}, request_options=request_options
        )

    async def accept(
        self,
        suggestion_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AgentSuggestionAcceptParams],
    ) -> AgentSuggestion:
        """Accepts an open suggestion: `guidance` adds its text to the agent's instructions, `eval_case` adds its
        question to the eval set `eval_id` (else to the agent's set "From suggestions"), `knowledge_gap` changes
        nothing."""
        return await self._call(
            "acceptAgentSuggestion",
            AgentSuggestion,
            path={"id": suggestion_id},
            body=params,
            request_options=request_options,
        )

    async def dismiss(self, suggestion_id: str, /, *, request_options: RequestOptions | None = None) -> AgentSuggestion:
        """Dismisses an open suggestion; nothing else changes."""
        return await self._call(
            "dismissAgentSuggestion", AgentSuggestion, path={"id": suggestion_id}, request_options=request_options
        )
