"""Connected accounts (Pages, Instagram, Threads, WhatsApp, Telegram and Discord bots, Slack apps) and the hosted
connect flow."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Account,
    AccountLink,
    AccountLinkParams,
    AccountListParams,
    AccountUpdateParams,
    AutomationSettings,
    AutomationSettingsUpdateParams,
    ConnectSession,
    ConnectSessionCreateParams,
    CreatedConnectSession,
    DiscordBotConnectParams,
    LineChannelConnectParams,
    MessagingProfile,
    MessagingProfileUpdateParams,
    SlackAppConnectParams,
    TeamsBotConnectParams,
    TelegramBotConnectParams,
    ViberBotConnectParams,
)
from ..pagination import AsyncPage
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource


class AsyncAccounts(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AccountListParams]
    ) -> AsyncPage[Account]:
        """Pages the connected accounts; filter with `workspace_id`, `provider`, `account_type` and `status`."""
        return await self._page("listAccounts", Account, query=params, request_options=request_options)

    async def retrieve(self, account_id: str, /, *, request_options: RequestOptions | None = None) -> Account:
        return await self._call("getAccount", Account, path={"id": account_id}, request_options=request_options)

    async def link(
        self, account_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[AccountLinkParams]
    ) -> AccountLink:
        """The m.me, ig.me, wa.me or t.me link that opens a conversation with the account, carrying `ref`.

        The ref comes back as the `entry_point` of the person's message. For the QR code (SVG), request
        `GET /v1/accounts/{id}/link?format=svg` yourself; this method reads the JSON answer.
        """
        query = {key: value for key, value in params.items() if key != "format"}
        return await self._call(
            "getAccountLink", AccountLink, path={"id": account_id}, query=query, request_options=request_options
        )

    async def update(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AccountUpdateParams],
    ) -> Account:
        return await self._call(
            "updateAccount", Account, path={"id": account_id}, body=params, request_options=request_options
        )

    async def disconnect(self, account_id: str, /, *, request_options: RequestOptions | None = None) -> Account:
        """Disconnects the account; answers with the account in its final state."""
        return await self._call("disconnectAccount", Account, path={"id": account_id}, request_options=request_options)

    async def connect_telegram(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TelegramBotConnectParams]
    ) -> Account:
        """Connects a Telegram bot by its BotFather token.

        The API does not take an Idempotency-Key here (the request holds a secret), so the SDK retries only a 429.
        """
        return await self._call("connectTelegramBot", Account, body=params, request_options=request_options)

    async def connect_discord(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[DiscordBotConnectParams]
    ) -> Account:
        """Connects a Discord bot by its token; its direct messages reach Opus over the Gateway.

        The API does not take an Idempotency-Key here (the request holds a secret), so the SDK retries only a 429.
        """
        return await self._call("connectDiscordBot", Account, body=params, request_options=request_options)

    async def connect_slack(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SlackAppConnectParams]
    ) -> Account:
        """Connects a Slack app by its bot token and signing secret (and rotation credentials).

        Set the app's Request URL to the answer's `provider_data["events_url"]`. The API does not take an
        Idempotency-Key here (the request holds secrets), so the SDK retries only a 429.
        """
        return await self._call("connectSlackApp", Account, body=params, request_options=request_options)

    async def connect_line(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[LineChannelConnectParams]
    ) -> Account:
        """Connects a LINE Official Account by its Messaging API channel's id and secret.

        The API does not take an Idempotency-Key here (the request holds a secret), so the SDK retries only a 429.
        """
        return await self._call("connectLineChannel", Account, body=params, request_options=request_options)

    async def connect_viber(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ViberBotConnectParams]
    ) -> Account:
        """Connects a Viber bot by its auth token.

        The API does not take an Idempotency-Key here (the request holds a secret), so the SDK retries only a 429.
        """
        return await self._call("connectViberBot", Account, body=params, request_options=request_options)

    async def connect_teams(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TeamsBotConnectParams]
    ) -> Account:
        """Connects a Microsoft Teams bot (the customer's own single-tenant Azure Bot) by its app id, secret and tenant.

        The API does not take an Idempotency-Key here (the request holds a secret), so the SDK retries only a 429.
        Set the answer's ``provider_data.messaging_endpoint`` as the bot's messaging endpoint in the Azure portal.
        """
        return await self._call("connectTeamsBot", Account, body=params, request_options=request_options)

    async def retrieve_messaging_profile(
        self, account_id: str, /, *, request_options: RequestOptions | None = None
    ) -> MessagingProfile:
        """The messaging profile Opus last set on the account, with its `status` (not_set, queued, applied, failed)."""
        return await self._call(
            "getMessagingProfile", MessagingProfile, path={"id": account_id}, request_options=request_options
        )

    async def update_messaging_profile(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessagingProfileUpdateParams],
    ) -> MessagingProfile:
        """Replaces the account's messaging profile (a field left out is removed); answers with it queued.

        The worker applies it to the platform. A PUT is idempotent by itself, so the SDK sends no Idempotency-Key.
        """
        return await self._call(
            "putMessagingProfile",
            MessagingProfile,
            path={"id": account_id},
            body=params,
            request_options=request_options,
        )

    async def retrieve_automation_settings(
        self, account_id: str, /, *, request_options: RequestOptions | None = None
    ) -> AutomationSettings:
        """The account's bot disclosure and automated private reply budget; the defaults until they are set."""
        return await self._call(
            "getAutomationSettings", AutomationSettings, path={"id": account_id}, request_options=request_options
        )

    async def update_automation_settings(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AutomationSettingsUpdateParams],
    ) -> AutomationSettings:
        """Replaces the account's automation settings; what the params leave out goes back to its default."""
        return await self._call(
            "putAutomationSettings",
            AutomationSettings,
            path={"id": account_id},
            body=params,
            request_options=request_options,
        )


class AsyncConnectSessions(AsyncAPIResource):
    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ConnectSessionCreateParams]
    ) -> CreatedConnectSession:
        """Starts a hosted connect flow for one of your customers; send them to the returned URL.

        The API does not take an Idempotency-Key here, so the SDK retries only a 429.
        """
        return await self._call(
            "createConnectSession", CreatedConnectSession, body=params, request_options=request_options
        )

    async def retrieve(self, session_id: str, /, *, request_options: RequestOptions | None = None) -> ConnectSession:
        """The session with its status and what it connected."""
        return await self._call(
            "getConnectSession", ConnectSession, path={"id": session_id}, request_options=request_options
        )


class AsyncConnect:
    def __init__(self, transport: AsyncTransport) -> None:
        self.sessions = AsyncConnectSessions(transport)
