"""Knowledge bases: your documents, indexed and searched by words and meaning with citations."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    KnowledgeBase,
    KnowledgeBaseCreateParams,
    KnowledgeBaseListParams,
    KnowledgeBaseUpdateParams,
    KnowledgeDocument,
    KnowledgeDocumentCreateParams,
    KnowledgeDocumentListParams,
    KnowledgeSearchParams,
    KnowledgeSearchResult,
)
from ..pagination import AsyncPage
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource


class AsyncKnowledgeBases(AsyncAPIResource):
    """Knowledge bases of a workspace, each embedded with one model of the AI gateway."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[KnowledgeBaseCreateParams]
    ) -> KnowledgeBase:
        """Creates a knowledge base; `503 service_not_available` until `knowledge_chunk` is priced."""
        return await self._call("createKnowledgeBase", KnowledgeBase, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[KnowledgeBaseListParams]
    ) -> AsyncPage[KnowledgeBase]:
        """Pages the knowledge bases, newest first."""
        return await self._page("listKnowledgeBases", KnowledgeBase, query=params, request_options=request_options)

    async def retrieve(self, base_id: str, /, *, request_options: RequestOptions | None = None) -> KnowledgeBase:
        return await self._call(
            "getKnowledgeBase", KnowledgeBase, path={"id": base_id}, request_options=request_options
        )

    async def update(
        self,
        base_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[KnowledgeBaseUpdateParams],
    ) -> KnowledgeBase:
        """Changes the name, the description or the metadata (merged)."""
        return await self._call(
            "updateKnowledgeBase", KnowledgeBase, path={"id": base_id}, body=params, request_options=request_options
        )

    async def delete(self, base_id: str, /, *, request_options: RequestOptions | None = None) -> KnowledgeBase:
        """Deletes the base with all its documents and chunks."""
        return await self._call(
            "deleteKnowledgeBase", KnowledgeBase, path={"id": base_id}, request_options=request_options
        )

    async def search(
        self, base_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[KnowledgeSearchParams]
    ) -> KnowledgeSearchResult:
        """Finds the chunks that answer `query`, with citations; `mode` is `hybrid`, `keyword` or `semantic`."""
        return await self._call(
            "searchKnowledgeBase",
            KnowledgeSearchResult,
            path={"id": base_id},
            body=params,
            request_options=request_options,
        )


class AsyncKnowledgeDocuments(AsyncAPIResource):
    """The documents of a knowledge base: text, a file or a URL, indexed on Opus's side."""

    async def create(
        self,
        base_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[KnowledgeDocumentCreateParams],
    ) -> KnowledgeDocument:
        """Adds a document (`text`, `content_base64` or `url`) and queues its index; it answers `queued`."""
        return await self._call(
            "createKnowledgeDocument",
            KnowledgeDocument,
            path={"id": base_id},
            body=params,
            request_options=request_options,
        )

    async def list(
        self,
        base_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[KnowledgeDocumentListParams],
    ) -> AsyncPage[KnowledgeDocument]:
        """Pages the base's documents, newest first; filter with `status`."""
        return await self._page(
            "listKnowledgeDocuments",
            KnowledgeDocument,
            path={"id": base_id},
            query=params,
            request_options=request_options,
        )

    async def retrieve(
        self, base_id: str, document_id: str, /, *, request_options: RequestOptions | None = None
    ) -> KnowledgeDocument:
        return await self._call(
            "getKnowledgeDocument",
            KnowledgeDocument,
            path={"id": base_id, "document_id": document_id},
            request_options=request_options,
        )

    async def reindex(
        self, base_id: str, document_id: str, /, *, request_options: RequestOptions | None = None
    ) -> KnowledgeDocument:
        """Queues the document's index again; a URL is fetched again."""
        return await self._call(
            "reindexKnowledgeDocument",
            KnowledgeDocument,
            path={"id": base_id, "document_id": document_id},
            request_options=request_options,
        )

    async def delete(
        self, base_id: str, document_id: str, /, *, request_options: RequestOptions | None = None
    ) -> KnowledgeDocument:
        """Deletes the document with its chunks."""
        return await self._call(
            "deleteKnowledgeDocument",
            KnowledgeDocument,
            path={"id": base_id, "document_id": document_id},
            request_options=request_options,
        )


class AsyncKnowledge:
    """`opus.knowledge`: the knowledge bases and their documents."""

    def __init__(self, transport: AsyncTransport) -> None:
        self.bases = AsyncKnowledgeBases(transport)
        self.documents = AsyncKnowledgeDocuments(transport)
