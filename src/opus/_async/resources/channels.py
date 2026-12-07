"""Opus's own channels: the web chat widget and email."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Account,
    EmailDomain,
    EmailDomainCreateParams,
    EmailDomainListParams,
    EmailInboxCreateParams,
    Widget,
    WidgetCreateParams,
    WidgetListParams,
    WidgetUpdateParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncWidgets(AsyncAPIResource):
    """Web chat widgets: each is an account of channel `webchat` whose visitors land in the inbox."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[WidgetCreateParams]
    ) -> Widget:
        """Creates a widget for the sites in `allowed_origins`; embed it with its `id`."""
        return await self._call("createWidget", Widget, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[WidgetListParams]
    ) -> AsyncPage[Widget]:
        """Pages the widgets, newest first."""
        return await self._page("listWidgets", Widget, query=params, request_options=request_options)

    async def retrieve(self, widget_id: str, /, *, request_options: RequestOptions | None = None) -> Widget:
        """One widget (`wgt_...`)."""
        return await self._call("getWidget", Widget, path={"id": widget_id}, request_options=request_options)

    async def update(
        self, widget_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[WidgetUpdateParams]
    ) -> Widget:
        """Changes a widget's name, greeting, color or allowed origins."""
        return await self._call(
            "updateWidget", Widget, path={"id": widget_id}, body=params, request_options=request_options
        )

    async def delete(self, widget_id: str, /, *, request_options: RequestOptions | None = None) -> Widget:
        """Removes a widget; its conversations stay in the inbox."""
        return await self._call("deleteWidget", Widget, path={"id": widget_id}, request_options=request_options)


class AsyncEmail(AsyncAPIResource):
    """The email channel: inboxes on in.opus.mn and the organization's verified sending domains."""

    async def create_inbox(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EmailInboxCreateParams]
    ) -> Account:
        """Creates an email inbox (an account of channel `email`); pass the sender as `**{"from": ...}`."""
        return await self._call("createEmailInbox", Account, body=params, request_options=request_options)

    async def create_domain(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EmailDomainCreateParams]
    ) -> EmailDomain:
        """Adds a sending domain; publish its `records` in DNS, then verify it."""
        return await self._call("createEmailDomain", EmailDomain, body=params, request_options=request_options)

    async def list_domains(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EmailDomainListParams]
    ) -> AsyncPage[EmailDomain]:
        """Pages the sending domains, newest first."""
        return await self._page("listEmailDomains", EmailDomain, query=params, request_options=request_options)

    async def retrieve_domain(self, domain_id: str, /, *, request_options: RequestOptions | None = None) -> EmailDomain:
        """One sending domain (`edom_...`) with its DNS records and status."""
        return await self._call("getEmailDomain", EmailDomain, path={"id": domain_id}, request_options=request_options)

    async def verify_domain(self, domain_id: str, /, *, request_options: RequestOptions | None = None) -> EmailDomain:
        """Asks for the domain's DNS records to be checked again."""
        return await self._call(
            "verifyEmailDomain", EmailDomain, path={"id": domain_id}, request_options=request_options
        )

    async def delete_domain(self, domain_id: str, /, *, request_options: RequestOptions | None = None) -> EmailDomain:
        """Removes a sending domain; inboxes on it send from their in.opus.mn address again."""
        return await self._call(
            "deleteEmailDomain", EmailDomain, path={"id": domain_id}, request_options=request_options
        )
