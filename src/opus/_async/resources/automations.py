"""Automation rules: on a comment, message or new conversation whose match holds, the rule's actions run in order."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Automation,
    AutomationCreateParams,
    AutomationListParams,
    AutomationRun,
    AutomationRunListParams,
    AutomationStats,
    AutomationStatsParams,
    AutomationTest,
    AutomationTestParams,
    AutomationUpdateParams,
    AutomationVersion,
    AutomationVersionListParams,
    ReplyToken,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncAutomations(AsyncAPIResource):
    """Rules that answer comments and messages: comment-to-DM, keyword replies, tags."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AutomationCreateParams]
    ) -> Automation:
        """Creates a rule: on `on` events whose `match` holds, its `actions` run in order.

        `on` is `comment.received`, `message.received` or `conversation.started`. The server holds every rule to
        its limits (one run per person and post on comments, the cooldown on messages, the private reply budget,
        the 24 hour window, handoffs, the kill switch). `status` is `enabled` by default; try a rule with `test`
        before you rely on it.
        """
        return await self._call("createAutomation", Automation, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AutomationListParams]
    ) -> AsyncPage[Automation]:
        """Pages the rules, newest first; filter with `status` and `on`."""
        return await self._page("listAutomations", Automation, query=params, request_options=request_options)

    async def retrieve(self, automation_id: str, /, *, request_options: RequestOptions | None = None) -> Automation:
        return await self._call(
            "getAutomation", Automation, path={"id": automation_id}, request_options=request_options
        )

    async def update(
        self,
        automation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AutomationUpdateParams],
    ) -> Automation:
        """Changes the members sent.

        `on`, `match`, `actions` and `limits` are replaced whole and save a new version; `name`, `description` and
        `metadata` change the rule in place. The status changes with `enable` and `disable`.
        """
        return await self._call(
            "updateAutomation", Automation, path={"id": automation_id}, body=params, request_options=request_options
        )

    async def delete(self, automation_id: str, /, *, request_options: RequestOptions | None = None) -> Automation:
        """Deletes the rule with its versions and runs; answers with it, `status: deleted`."""
        return await self._call(
            "deleteAutomation", Automation, path={"id": automation_id}, request_options=request_options
        )

    async def enable(self, automation_id: str, /, *, request_options: RequestOptions | None = None) -> Automation:
        """The rule runs on the events that arrive from now on."""
        return await self._call(
            "enableAutomation", Automation, path={"id": automation_id}, request_options=request_options
        )

    async def disable(self, automation_id: str, /, *, request_options: RequestOptions | None = None) -> Automation:
        """The rule stops running; runs in progress finish what they began."""
        return await self._call(
            "disableAutomation", Automation, path={"id": automation_id}, request_options=request_options
        )

    async def test(
        self,
        automation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AutomationTestParams],
    ) -> AutomationTest:
        """Says what the rule would do on a stored event (`event_id`) or a `sample`, and why, doing nothing.

        The answer lists each condition checked, the limit that would stop the run and what each action would do.
        """
        return await self._call(
            "testAutomation", AutomationTest, path={"id": automation_id}, body=params, request_options=request_options
        )

    async def list_runs(
        self,
        automation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AutomationRunListParams],
    ) -> AsyncPage[AutomationRun]:
        """Pages the rule's runs of the last 30 days, newest first; filter with `status`."""
        return await self._page(
            "listAutomationRuns",
            AutomationRun,
            path={"id": automation_id},
            query=params,
            request_options=request_options,
        )

    async def stats(
        self,
        automation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AutomationStatsParams],
    ) -> AutomationStats:
        """Counts the rule's runs by status, the skipped ones by reason and each action type by status."""
        return await self._call(
            "getAutomationStats",
            AutomationStats,
            path={"id": automation_id},
            query=params,
            request_options=request_options,
        )

    async def list_versions(
        self,
        automation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AutomationVersionListParams],
    ) -> AsyncPage[AutomationVersion]:
        """Pages the rule's saved versions, newest first."""
        return await self._page(
            "listAutomationVersions",
            AutomationVersion,
            path={"id": automation_id},
            query=params,
            request_options=request_options,
        )

    async def redeem_reply_grant(self, run_id: str, /, *, request_options: RequestOptions | None = None) -> ReplyToken:
        """Redeems the reply token grant of a run (`reply_grant` of `automation.matched`, from a `notify` action).

        Issues a reply token of the calling key for the run's conversation, once and before the grant expires; the
        key needs `inbox:send` and must see the conversation. Events never carry the token: this answer is the only
        one that holds it.
        """
        return await self._call(
            "redeemAutomationReplyGrant", ReplyToken, path={"id": run_id}, request_options=request_options
        )
