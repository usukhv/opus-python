"""Approvals: what waits for a person (an agent's draft, a broadcast, an e-barimt void) in one list."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import Approval, ApprovalApproveParams, ApprovalListParams, ApprovalRejectParams
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncApprovals(AsyncAPIResource):
    """What waits for a person's decision, approved or rejected in one place as its own route would."""

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ApprovalListParams]
    ) -> AsyncPage[Approval]:
        """Pages the approvals, newest first; filter with `status`, `kind`, `workspace_id`, `agent_id` and
        `conversation_id`."""
        return await self._page("listApprovals", Approval, query=params, request_options=request_options)

    async def retrieve(self, approval_id: str, /, *, request_options: RequestOptions | None = None) -> Approval:
        """One approval with its proposal: the draft's text, the broadcast's audience or the receipt to void."""
        return await self._call("getApproval", Approval, path={"id": approval_id}, request_options=request_options)

    async def approve(
        self,
        approval_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ApprovalApproveParams],
    ) -> Approval:
        """Approves it: a draft is sent (`edited_text` replaces its text), a broadcast scheduled, a receipt voided.

        Only a person's key decides, never the one that asked.
        """
        return await self._call(
            "approveApproval", Approval, path={"id": approval_id}, body=params, request_options=request_options
        )

    async def reject(
        self,
        approval_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ApprovalRejectParams],
    ) -> Approval:
        """Rejects it: the draft is discarded, the broadcast canceled, the void request refused; `note` says why."""
        return await self._call(
            "rejectApproval", Approval, path={"id": approval_id}, body=params, request_options=request_options
        )
