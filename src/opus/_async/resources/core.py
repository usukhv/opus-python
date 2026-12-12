"""The platform-core resources: the calling key, workspaces, API keys, the audit log, the request log and usage."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    ApiKey,
    ApiKeyCreateParams,
    ApiKeyListParams,
    ApiKeyPresetList,
    AuditEntry,
    AuditListParams,
    CreatedApiKey,
    LoggedRequest,
    Me,
    RequestListParams,
    UsageParams,
    UsageTotalList,
    Workspace,
    WorkspaceCreateParams,
    WorkspaceListParams,
    WorkspaceUpdateParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncMeResource(AsyncAPIResource):
    async def retrieve(self, *, request_options: RequestOptions | None = None) -> Me:
        """The organization, what the calling key may do and today's usage. Call it first to check a key."""
        return await self._call("getMe", Me, request_options=request_options)


class AsyncWorkspaces(AsyncAPIResource):
    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[WorkspaceCreateParams]
    ) -> Workspace:
        """Creates a workspace for one of your customers; `external_id` must be unique in the organization."""
        return await self._call("createWorkspace", Workspace, body=params, request_options=request_options)

    async def retrieve(self, workspace_id: str, /, *, request_options: RequestOptions | None = None) -> Workspace:
        return await self._call("getWorkspace", Workspace, path={"id": workspace_id}, request_options=request_options)

    async def update(
        self,
        workspace_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WorkspaceUpdateParams],
    ) -> Workspace:
        """Sets the workspace's `outcome_rules` (hours, no defaults; `None` turns them off)."""
        return await self._call(
            "updateWorkspace", Workspace, path={"id": workspace_id}, body=params, request_options=request_options
        )

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[WorkspaceListParams]
    ) -> AsyncPage[Workspace]:
        return await self._page("listWorkspaces", Workspace, query=params, request_options=request_options)


class AsyncApiKeys(AsyncAPIResource):
    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ApiKeyCreateParams]
    ) -> CreatedApiKey:
        """Creates a key. The full key is in `key` and is never shown again.

        The API does not take an Idempotency-Key here (the answer holds a secret), so the SDK retries only a 429.
        """
        return await self._call("createApiKey", CreatedApiKey, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ApiKeyListParams]
    ) -> AsyncPage[ApiKey]:
        return await self._page("listApiKeys", ApiKey, query=params, request_options=request_options)

    async def presets(self, *, request_options: RequestOptions | None = None) -> ApiKeyPresetList:
        """The named presets `create` takes in `preset` (read_only, triage, responder, marketer), in one page."""
        return await self._call("listApiKeyPresets", ApiKeyPresetList, request_options=request_options)

    async def revoke(self, key_id: str, /, *, request_options: RequestOptions | None = None) -> ApiKey:
        """Revokes a key at once; answers with the key as `status: revoked`."""
        return await self._call("revokeApiKey", ApiKey, path={"id": key_id}, request_options=request_options)


class AsyncAudit(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AuditListParams]
    ) -> AsyncPage[AuditEntry]:
        """Pages the audit log, newest first; `action` keeps one kind of entry, such as `api_key.created`."""
        return await self._page("listAuditEntries", AuditEntry, query=params, request_options=request_options)


class AsyncRequests(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[RequestListParams]
    ) -> AsyncPage[LoggedRequest]:
        """Pages the request log of the last 30 days, newest first."""
        return await self._page("listRequests", LoggedRequest, query=params, request_options=request_options)

    async def retrieve(self, request_id: str, /, *, request_options: RequestOptions | None = None) -> LoggedRequest:
        """One logged request by its id, the `X-Request-Id` of the response."""
        return await self._call("getRequest", LoggedRequest, path={"id": request_id}, request_options=request_options)


class AsyncUsage(AsyncAPIResource):
    async def retrieve(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[UsageParams]
    ) -> UsageTotalList:
        """Usage totals over a range of UTC days, grouped by `day` (default), `kind` or `channel`. Always one page."""
        return await self._call("getUsage", UsageTotalList, query=params, request_options=request_options)
