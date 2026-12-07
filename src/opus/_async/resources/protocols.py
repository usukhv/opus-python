"""Protocol management and the connections hub."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import Connection, ConnectionListParams, Protocol, ProtocolList, ProtocolListParams, ProtocolUpdateParams
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncProtocols(AsyncAPIResource):
    """Which protocols (REST, GraphQL, MCP, SSE, WebSocket, webhooks) the organization or a workspace takes.

    A change is honoured by every API and stream process within 2 seconds; requests over a protocol that is off
    answer `403 protocol_disabled`.
    """

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ProtocolListParams]
    ) -> ProtocolList:
        """Every protocol as it applies to the organization, or to one workspace with `workspace_id`."""
        return await self._call("listProtocols", ProtocolList, query=params, request_options=request_options)

    async def update(
        self, protocol: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[ProtocolUpdateParams]
    ) -> Protocol:
        """Turns a protocol on or off or sets its browser origins; `inherit=True` drops a workspace's own setting."""
        return await self._call(
            "updateProtocol", Protocol, path={"protocol": protocol}, body=params, request_options=request_options
        )


class AsyncConnections(AsyncAPIResource):
    """Every connection of the organization in one list: accounts, webhook endpoints, AI tools, API keys, domains."""

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ConnectionListParams]
    ) -> AsyncPage[Connection]:
        """Pages the connections newest first, each with its `status`; filter by `kind` or `workspace_id`."""
        return await self._page("listConnections", Connection, query=params, request_options=request_options)
