"""Sends requests: headers, timeout, retries with backoff and the Idempotency-Key reused across retries."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import Any

import httpx

from .. import _time
from .._base import (
    APIRequest,
    ClientConfig,
    ModelT,
    PreparedRequest,
    build_items,
    build_model,
    parse_body,
    prepare,
)
from .._retry import retry_delay
from ..errors import OpusConnectionError, OpusError, OpusTimeoutError, error_from_response
from .pagination import AsyncPage


class AsyncTransport:
    def __init__(self, config: ClientConfig, http_client: httpx.AsyncClient) -> None:
        self.config = config
        self._http = http_client

    async def request(self, req: APIRequest, cast_to: type[ModelT]) -> ModelT:
        """Sends the request and parses the answer into `cast_to`."""
        return await self.request_with(req, cast_to.model_validate)

    async def request_with(self, req: APIRequest, parse: Callable[[object], ModelT]) -> ModelT:
        """Sends the request and parses the answer with `parse`, which may pick the model from the data."""
        response = await self.send(req)
        return build_model(parse, parse_body(response), response)

    async def request_raw(self, req: APIRequest) -> Any:
        """Sends the request and returns the parsed JSON as it is."""
        return parse_body(await self.send(req))

    async def request_list(self, req: APIRequest, item_type: type[ModelT]) -> AsyncPage[ModelT]:
        """Sends the request of a list operation and returns its first page."""
        return await self.request_list_with(req, item_type.model_validate)

    async def request_list_with(self, req: APIRequest, parse: Callable[[object], ModelT]) -> AsyncPage[ModelT]:
        """Like `request_list`, with each item parsed by `parse`."""
        response = await self.send(req)
        body = parse_body(response)
        items, described = build_items(parse, body, response)

        async def load(cursor: str) -> AsyncPage[ModelT]:
            query = {**(req.query or {}), "cursor": cursor}
            return await self.request_list_with(dataclasses.replace(req, query=query), parse)

        return AsyncPage(items, body if isinstance(body, dict) else {}, described, load)

    async def send(self, req: APIRequest) -> httpx.Response:
        """Sends the request, repeating it as the retry rules allow; returns the successful response."""
        prepared = prepare(self.config, req)
        retries = 0
        while True:
            error: OpusError
            try:
                response = await self._attempt(prepared)
                if response.is_success:
                    return response
                error = error_from_response(response)
            except OpusConnectionError as caught:
                error = caught
            delay = retry_delay(error, retries, prepared.max_retries, prepared.safe)
            if delay is None:
                raise error
            await _time.async_sleep(delay)
            retries += 1

    async def _attempt(self, prepared: PreparedRequest) -> httpx.Response:
        """One attempt, body included, under its own timeout."""
        try:
            return await self._http.request(
                prepared.method,
                prepared.url,
                params=prepared.params,
                headers=prepared.headers,
                content=prepared.content,
                timeout=prepared.timeout,
            )
        except httpx.TimeoutException as cause:
            raise OpusTimeoutError(f"Request timed out after {prepared.timeout:g} s.") from cause
        except httpx.HTTPError as cause:
            raise OpusConnectionError(f"Connection error: {cause}") from cause
