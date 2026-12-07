"""Test mode: the test helpers and the sandbox claim."""

from __future__ import annotations

from collections.abc import Mapping

from typing_extensions import NotRequired, TypedDict, Unpack

from ..._base import RequestOptions
from ...types import (
    Account,
    BillingBalance,
    SandboxClaim,
    SandboxClaimParams,
    SimulateBillingBalanceParams,
    SimulateCommentParams,
    SimulatedEvent,
    SimulateFormAnswerParams,
    SimulateLeadParams,
    SimulateMessageParams,
    SimulateMessengerEventParams,
    SmsKeywordResult,
)
from ._resource import AsyncAPIResource

# `from` is a Python keyword, so a call cannot name it: the helpers take it as `from_` and send it as `from`.
# `**{"from": ...}` still works. This is SimulateInboundSmsParams with `from` optional, for the calls that pass `from_`;
# tests/test_resources.py keeps its keys equal to the generated ones.
SimulateInboundSmsKwargs = TypedDict(
    "SimulateInboundSmsKwargs",
    {
        "from": NotRequired[str],
        "text": str,
        "workspace_id": NotRequired[str],
    },
)


def _with_from(params: Mapping[str, object], from_: str | None) -> dict[str, object]:
    """The body of a test helper: `params` with `from_` sent as `from`."""
    body = dict(params)
    if from_ is not None:
        if "from" in body:
            raise TypeError("pass the sender once: as from_ or as **{'from': ...}, not both")
        body["from"] = from_
    return body


class AsyncTestHelpers(AsyncAPIResource):
    """What a platform or a person would do, done on request. Test mode only (an `opus_test_` key).

    A live key is refused with `test_mode_required`. Each helper goes through the same queue and processing as
    a real webhook, so the resource and its events follow a moment later; the answer says only what was queued.
    """

    async def simulate_message(
        self,
        *,
        from_: str | None = None,
        request_options: RequestOptions | None = None,
        **params: Unpack[SimulateMessageParams],
    ) -> SimulatedEvent:
        """A simulated person writes a text message to a test account; `from_` is the sender's id (`from`)."""
        body = _with_from(params, from_)
        return await self._call("simulateInboundMessage", SimulatedEvent, body=body, request_options=request_options)

    async def simulate_form_answer(
        self,
        session_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[SimulateFormAnswerParams],
    ) -> SimulatedEvent:
        """The person of a chat form session answers the question asked now.

        `text` as typed, `option` as a tap of its choice (from 0; -1 taps Skip), or `flow_response` for a session
        asked as a WhatsApp Flow.
        """
        return await self._call(
            "simulateFormAnswer", SimulatedEvent, path={"id": session_id}, body=params, request_options=request_options
        )

    async def simulate_comment(
        self,
        *,
        from_: str | None = None,
        request_options: RequestOptions | None = None,
        **params: Unpack[SimulateCommentParams],
    ) -> SimulatedEvent:
        """A simulated person comments under a post of a test Page or Instagram account; `from_` is the commenter."""
        body = _with_from(params, from_)
        return await self._call("simulateComment", SimulatedEvent, body=body, request_options=request_options)

    async def simulate_lead(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SimulateLeadParams]
    ) -> SimulatedEvent:
        """A simulated person submits a lead form of a test Page."""
        return await self._call("simulateLead", SimulatedEvent, body=params, request_options=request_options)

    async def simulate_messenger_event(
        self,
        *,
        from_: str | None = None,
        request_options: RequestOptions | None = None,
        **params: Unpack[SimulateMessengerEventParams],
    ) -> SimulatedEvent:
        """A simulated person answers a Messenger form of a test Page, or ends a Messenger lead ad's questions."""
        body = _with_from(params, from_)
        return await self._call("simulateMessengerEvent", SimulatedEvent, body=body, request_options=request_options)

    async def simulate_inbound_sms(
        self,
        *,
        from_: str | None = None,
        request_options: RequestOptions | None = None,
        **params: Unpack[SimulateInboundSmsKwargs],
    ) -> SmsKeywordResult:
        """Applies an SMS the organization received from `from_` (`from`, required one way or the other).

        STOP opts the number out of SMS, START opts it in again. With a workspace (`workspace_id`, or the key's own)
        the SMS is also an inbound message of the workspace's SMS conversation, and automation rules run on it.
        """
        body = _with_from(params, from_)
        if "from" not in body:
            raise TypeError("simulate_inbound_sms() needs the sender: from_='+976...'")
        return await self._call("simulateInboundSms", SmsKeywordResult, body=body, request_options=request_options)

    async def disconnect_account(self, account_id: str, /, *, request_options: RequestOptions | None = None) -> Account:
        """Moves a test account to `needs_reconnect`, as when the platform stops accepting its credential."""
        return await self._call(
            "simulateAccountDisconnect", Account, path={"id": account_id}, request_options=request_options
        )

    async def reconnect_account(self, account_id: str, /, *, request_options: RequestOptions | None = None) -> Account:
        """Makes a disconnected test account active again."""
        return await self._call(
            "simulateAccountReconnect", Account, path={"id": account_id}, request_options=request_options
        )

    async def simulate_billing_balance(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SimulateBillingBalanceParams]
    ) -> BillingBalance:
        """Gives the test organization a simulated balance; a send that costs more is refused with
        `insufficient_balance`, nothing is charged. `available=None` removes it."""
        return await self._call("simulateBillingBalance", BillingBalance, body=params, request_options=request_options)


class AsyncSandbox(AsyncAPIResource):
    """Sandboxes. Creating one needs no key (`POST /v1/sandbox`) and is not a method of this client, which always
    sends one; claiming one is."""

    async def claim(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SandboxClaimParams]
    ) -> SandboxClaim:
        """Makes the sandbox the claim token names the test mode of this key's organization.

        The sandbox's keys are revoked; the answer carries the one new `opus_test_` key, returned only here.
        """
        return await self._call("claimSandbox", SandboxClaim, body=params, request_options=request_options)
