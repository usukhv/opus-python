from __future__ import annotations

from collections.abc import Callable, Mapping

from ..._base import ModelT, Query, RequestOptions, operation_request
from ..._generated.operations import OperationId
from ..pagination import AsyncPage
from ..transport import AsyncTransport


class AsyncAPIResource:
    """A namespace of the client. Method, path and idempotency come from the generated operation map."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    async def _call(
        self,
        operation_id: OperationId,
        cast_to: type[ModelT],
        *,
        path: Mapping[str, str] | None = None,
        query: Query | None = None,
        body: object = None,
        request_options: RequestOptions | None = None,
    ) -> ModelT:
        req = operation_request(operation_id, path=path, query=query, body=body, options=request_options)
        return await self._transport.request(req, cast_to)

    async def _page(
        self,
        operation_id: OperationId,
        item_type: type[ModelT],
        *,
        path: Mapping[str, str] | None = None,
        query: Query | None = None,
        request_options: RequestOptions | None = None,
    ) -> AsyncPage[ModelT]:
        req = operation_request(operation_id, path=path, query=query, options=request_options)
        return await self._transport.request_list(req, item_type)

    async def _call_with(
        self,
        operation_id: OperationId,
        parse: Callable[[object], ModelT],
        *,
        path: Mapping[str, str] | None = None,
        query: Query | None = None,
        request_options: RequestOptions | None = None,
    ) -> ModelT:
        """Like `_call` for an answer whose model depends on the data (an event, by its `type`)."""
        req = operation_request(operation_id, path=path, query=query, options=request_options)
        return await self._transport.request_with(req, parse)

    async def _page_with(
        self,
        operation_id: OperationId,
        parse: Callable[[object], ModelT],
        *,
        path: Mapping[str, str] | None = None,
        query: Query | None = None,
        request_options: RequestOptions | None = None,
    ) -> AsyncPage[ModelT]:
        req = operation_request(operation_id, path=path, query=query, options=request_options)
        return await self._transport.request_list_with(req, parse)
