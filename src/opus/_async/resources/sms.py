"""SMS: messages (asynchronous: 202 with the message `queued`), the estimate, senders and the opt-out list."""

from __future__ import annotations

from collections.abc import Callable

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    SmsEstimate,
    SmsEstimateParams,
    SmsMessage,
    SmsMessageListParams,
    SmsOptOut,
    SmsOptOutAddParams,
    SmsOptOutListParams,
    SmsOtp,
    SmsOtpSendParams,
    SmsOtpVerifyParams,
    SmsSenderList,
    SmsSendParams,
)
from ..pagination import AsyncPage
from ..poll import poll_until
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource

FINAL_SMS_STATUSES = frozenset({"sent", "delivered", "failed"})
"""Statuses after which the hand-over to the operator is over. An unknown (newer) status keeps the wait going."""


class AsyncSmsMessages(AsyncAPIResource):
    async def send(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SmsSendParams]
    ) -> SmsMessage:
        """Queues one SMS.

        Returns the message as the API answered (`202`), `status: queued`; follow it with the `sms.message.*`
        webhooks, `retrieve` or `wait_for`.
        """
        return await self._call("sendSms", SmsMessage, body=params, request_options=request_options)

    async def retrieve(self, message_id: str, /, *, request_options: RequestOptions | None = None) -> SmsMessage:
        return await self._call("getSmsMessage", SmsMessage, path={"id": message_id}, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SmsMessageListParams]
    ) -> AsyncPage[SmsMessage]:
        """Pages the SMS messages; filter with `workspace_id`, `status` and `to`."""
        return await self._page("listSmsMessages", SmsMessage, query=params, request_options=request_options)

    async def wait_for(
        self,
        message_id: str,
        /,
        *,
        timeout: float | None = None,
        poll_interval: float | None = None,
        until: Callable[[SmsMessage], bool] | None = None,
        initial: SmsMessage | None = None,
    ) -> SmsMessage:
        """Polls the message until it is `sent` (handed to the operator), `delivered` or `failed`.

        A failed message is returned, not raised: check `status` and `last_error`. To wait for the delivery
        report pass `until=lambda m: m.status in ("delivered", "failed")`. A message with a later `send_at` stays
        `queued` until then. Raises `OpusWaitTimeoutError` when `timeout` (seconds) runs out.
        """

        async def load() -> SmsMessage:
            return await self.retrieve(message_id)

        return await poll_until(
            load,
            lambda message: message.status in FINAL_SMS_STATUSES,
            lambda message: f"SMS {message_id} (status {message.status})",
            initial=initial,
            timeout=timeout,
            poll_interval=poll_interval,
            until=until,
        )

    async def send_and_wait(
        self,
        *,
        timeout: float | None = None,
        poll_interval: float | None = None,
        until: Callable[[SmsMessage], bool] | None = None,
        request_options: RequestOptions | None = None,
        **params: Unpack[SmsSendParams],
    ) -> SmsMessage:
        """`send`, then `wait_for` the result. `request_options` apply to the send."""
        message = await self.send(request_options=request_options, **params)
        return await self.wait_for(
            message.id, timeout=timeout, poll_interval=poll_interval, until=until, initial=message
        )


class AsyncSmsSenders(AsyncAPIResource):
    async def list(self, *, request_options: RequestOptions | None = None) -> SmsSenderList:
        """The senders registered for the organization. Always one page."""
        return await self._call("listSmsSenders", SmsSenderList, request_options=request_options)


class AsyncSmsOptOuts(AsyncAPIResource):
    async def add(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SmsOptOutAddParams]
    ) -> SmsOptOut:
        """Puts a number on the organization's opt-out list; no SMS goes to it afterwards."""
        return await self._call("addSmsOptOut", SmsOptOut, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SmsOptOutListParams]
    ) -> AsyncPage[SmsOptOut]:
        return await self._page("listSmsOptOuts", SmsOptOut, query=params, request_options=request_options)

    async def remove(self, opt_out_id: str, /, *, request_options: RequestOptions | None = None) -> SmsOptOut:
        return await self._call("removeSmsOptOut", SmsOptOut, path={"id": opt_out_id}, request_options=request_options)


class AsyncSmsOtps(AsyncAPIResource):
    async def send(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SmsOtpSendParams]
    ) -> SmsOtp:
        """Sends a fresh one-time code to the number. Returns the code's record (`202`), never the code; a newer
        code cancels the older one, and a number gets at most 3 codes in 10 minutes."""
        return await self._call("sendSmsOtp", SmsOtp, body=params, request_options=request_options)

    async def verify(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SmsOtpVerifyParams]
    ) -> SmsOtp:
        """Checks a code (by the record's `id`, or the newest code of `to`): `verified` is true when it matched."""
        return await self._call("verifySmsOtp", SmsOtp, body=params, request_options=request_options)


class AsyncSms(AsyncAPIResource):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.messages = AsyncSmsMessages(transport)
        self.senders = AsyncSmsSenders(transport)
        self.opt_outs = AsyncSmsOptOuts(transport)
        self.otp = AsyncSmsOtps(transport)

    async def estimate(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SmsEstimateParams]
    ) -> SmsEstimate:
        """Encoding and segments of a text, without sending or counting anything."""
        return await self._call("estimateSms", SmsEstimate, body=params, request_options=request_options)
