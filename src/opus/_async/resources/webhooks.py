"""Webhook endpoints, deliveries and signature verification."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...errors import OpusError
from ...types import (
    CreatedWebhookEndpoint,
    Event,
    TestPingEvent,
    WebhookDelivery,
    WebhookDeliveryListParams,
    WebhookEndpoint,
    WebhookEndpointCreateParams,
    WebhookEndpointListParams,
    WebhookEndpointStats,
    WebhookEndpointStatsParams,
    WebhookEndpointUpdateParams,
    WebhookSecretRotateParams,
)
from ...webhooks import (
    DEFAULT_TOLERANCE_SECONDS,
    HeadersInput,
    RawBody,
    WebhookSecret,
    secret_list,
    unwrap_webhook,
    verify_webhook,
)
from ..pagination import AsyncPage
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource


class AsyncWebhookEndpoints(AsyncAPIResource):
    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[WebhookEndpointCreateParams]
    ) -> CreatedWebhookEndpoint:
        """Registers an HTTPS endpoint. The signing secret (`whsec_...`) is in `secret` and is returned only here.

        The API does not take an Idempotency-Key here, so the SDK retries only a 429.
        """
        return await self._call(
            "createWebhookEndpoint", CreatedWebhookEndpoint, body=params, request_options=request_options
        )

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[WebhookEndpointListParams]
    ) -> AsyncPage[WebhookEndpoint]:
        return await self._page("listWebhookEndpoints", WebhookEndpoint, query=params, request_options=request_options)

    async def update(
        self,
        endpoint_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WebhookEndpointUpdateParams],
    ) -> WebhookEndpoint:
        """Changes the given members (URL, event types, filters, description, metadata, API version)."""
        return await self._call(
            "updateWebhookEndpoint",
            WebhookEndpoint,
            path={"id": endpoint_id},
            body=params,
            request_options=request_options,
        )

    async def rotate_secret(
        self,
        endpoint_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WebhookSecretRotateParams],
    ) -> CreatedWebhookEndpoint:
        """Issues a new signing secret, returned only here.

        The replaced secret keeps signing for `overlap_seconds` (default one day), so verify with both until
        then. Not idempotent: the SDK retries only a 429.
        """
        return await self._call(
            "rotateWebhookEndpointSecret",
            CreatedWebhookEndpoint,
            path={"id": endpoint_id},
            body=params,
            request_options=request_options,
        )

    async def stats(
        self,
        endpoint_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WebhookEndpointStatsParams],
    ) -> WebhookEndpointStats:
        """The endpoint's deliveries per hour or UTC day (delivered, pending, dead, attempts) with their totals."""
        return await self._call(
            "getWebhookEndpointStats",
            WebhookEndpointStats,
            path={"id": endpoint_id},
            query=params,
            request_options=request_options,
        )

    async def disable(self, endpoint_id: str, /, *, request_options: RequestOptions | None = None) -> WebhookEndpoint:
        """Stops deliveries to the endpoint; answers with it as `status: disabled`."""
        return await self._call(
            "disableWebhookEndpoint", WebhookEndpoint, path={"id": endpoint_id}, request_options=request_options
        )

    async def enable(self, endpoint_id: str, /, *, request_options: RequestOptions | None = None) -> WebhookEndpoint:
        """Lets a disabled endpoint receive events again and starts its failure window over.

        Works whether it was disabled on request or by Opus (`disabled_reason` `auto_failing`). Dead deliveries
        stay dead: redeliver them.
        """
        return await self._call(
            "enableWebhookEndpoint", WebhookEndpoint, path={"id": endpoint_id}, request_options=request_options
        )


class AsyncWebhookDeliveries(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[WebhookDeliveryListParams]
    ) -> AsyncPage[WebhookDelivery]:
        """Pages delivery attempts, newest first; filter with `status` (`pending`, `delivered`, `dead`)."""
        return await self._page("listWebhookDeliveries", WebhookDelivery, query=params, request_options=request_options)

    async def redeliver(self, delivery_id: str, /, *, request_options: RequestOptions | None = None) -> WebhookDelivery:
        """Queues the same event to the same endpoint again."""
        return await self._call(
            "redeliverWebhookDelivery", WebhookDelivery, path={"id": delivery_id}, request_options=request_options
        )


class AsyncWebhooks(AsyncAPIResource):
    def __init__(self, transport: AsyncTransport, secret: WebhookSecret | None) -> None:
        super().__init__(transport)
        self.endpoints = AsyncWebhookEndpoints(transport)
        self.deliveries = AsyncWebhookDeliveries(transport)
        self._secrets = secret_list(secret)

    async def send_test_event(self, *, request_options: RequestOptions | None = None) -> TestPingEvent:
        """Emits a `test.ping` event to every endpoint subscribed to it, and answers with the event."""
        return await self._call("sendTestWebhookEvent", TestPingEvent, request_options=request_options)

    def unwrap(
        self,
        raw_body: RawBody,
        headers: HeadersInput,
        secret: WebhookSecret | None = None,
        *,
        tolerance_seconds: float = DEFAULT_TOLERANCE_SECONDS,
        now: float | None = None,
    ) -> Event:
        """Verifies a delivery's signature and timestamp and returns the event as the model of its type.

        Pass the raw body (bytes or text as received), the request headers, and the endpoint secret unless the
        client was built with `webhook_secret` (or OPUS_WEBHOOK_SECRET). While a rotated secret overlaps, pass
        both secrets as a list. Raises `WebhookVerificationError`; answer it with 400. Does no I/O, so it is a
        plain method on both clients.
        """
        return unwrap_webhook(raw_body, headers, self._secret_or(secret), tolerance_seconds=tolerance_seconds, now=now)

    def verify(
        self,
        raw_body: RawBody,
        headers: HeadersInput,
        secret: WebhookSecret | None = None,
        *,
        tolerance_seconds: float = DEFAULT_TOLERANCE_SECONDS,
        now: float | None = None,
    ) -> None:
        """Like `unwrap` without parsing the body."""
        verify_webhook(raw_body, headers, self._secret_or(secret), tolerance_seconds=tolerance_seconds, now=now)

    def _secret_or(self, secret: WebhookSecret | None) -> tuple[str, ...]:
        value = secret_list(secret) or self._secrets
        if not value:
            raise OpusError("No webhook secret: pass it, or set webhook_secret or OPUS_WEBHOOK_SECRET.")
        return value
