"""Cursor pagination of the v1 list envelope."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Any, Generic, TypeVar

from .._response import APIResponse
from ..errors import OpusError

T = TypeVar("T")


class AsyncPage(Generic[T]):
    """One page of a list.

    `data` holds its items; `next_page()` loads the next one. Iterating a page with `async for` yields its items
    and those of every later page.
    """

    def __init__(
        self,
        data: list[T],
        body: dict[str, Any],
        api_response: APIResponse,
        load: Callable[[str], Coroutine[Any, Any, AsyncPage[T]]],
    ) -> None:
        cursor = body.get("next_cursor")
        self.data = data
        self.has_more = body.get("has_more") is True
        self.next_cursor: str | None = cursor if isinstance(cursor, str) and cursor != "" else None
        self.body = body
        """The envelope as the API sent it, with any members of a particular list (such as `group_by`)."""
        self.api_response = api_response
        self._load = load

    def has_next_page(self) -> bool:
        return self.has_more and self.next_cursor is not None

    async def next_page(self) -> AsyncPage[T]:
        """Loads the next page. Check `has_next_page()` first: on the last page this raises."""
        if self.next_cursor is None or not self.has_more:
            raise OpusError("This is the last page; check has_next_page() before calling next_page().")
        return await self._load(self.next_cursor)

    async def iter_pages(self) -> AsyncIterator[AsyncPage[T]]:
        """This page and every later one."""
        page = self
        yield page
        while page.has_next_page():
            page = await page.next_page()
            yield page

    async def __aiter__(self) -> AsyncIterator[T]:
        async for page in self.iter_pages():
            for item in page.data:
                yield item

    def __repr__(self) -> str:
        return f"{type(self).__name__}(items={len(self.data)}, has_more={self.has_more})"
