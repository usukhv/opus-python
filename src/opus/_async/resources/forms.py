"""Chat forms: forms, surveys and quizzes asked in a conversation one question per message, with their sessions and
responses."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Form,
    FormCreateParams,
    FormListParams,
    FormResponse,
    FormResponseListParams,
    FormSession,
    FormSessionStartParams,
    FormTestParams,
    FormTestResult,
    FormUpdateParams,
    FormVersion,
    FormVersionListParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncForms(AsyncAPIResource):
    """Chat forms, surveys and quizzes; publish one, then start sessions of it in conversations."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[FormCreateParams]
    ) -> Form:
        """Creates a draft form (`form`, `survey` or `quiz`).

        A question a channel in `channels` cannot show is refused with `not_supported` and a hint.
        """
        return await self._call("createForm", Form, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[FormListParams]
    ) -> AsyncPage[Form]:
        """Pages the forms, newest first; filter with `status` and `kind`."""
        return await self._page("listForms", Form, query=params, request_options=request_options)

    async def retrieve(self, form_id: str, /, *, request_options: RequestOptions | None = None) -> Form:
        return await self._call("getForm", Form, path={"id": form_id}, request_options=request_options)

    async def update(
        self, form_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[FormUpdateParams]
    ) -> Form:
        """Changes the members sent; a change of the definition saves a new version, asked once published."""
        return await self._call("updateForm", Form, path={"id": form_id}, body=params, request_options=request_options)

    async def archive(self, form_id: str, /, *, request_options: RequestOptions | None = None) -> Form:
        """Archives the form: no new session starts; the responses stay."""
        return await self._call("archiveForm", Form, path={"id": form_id}, request_options=request_options)

    async def publish(self, form_id: str, /, *, request_options: RequestOptions | None = None) -> Form:
        """Makes the newest version the one new sessions ask."""
        return await self._call("publishForm", Form, path={"id": form_id}, request_options=request_options)

    async def list_versions(
        self,
        form_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[FormVersionListParams],
    ) -> AsyncPage[FormVersion]:
        """Pages the form's saved versions, newest first."""
        return await self._page(
            "listFormVersions", FormVersion, path={"id": form_id}, query=params, request_options=request_options
        )

    async def test(
        self, form_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[FormTestParams]
    ) -> FormTestResult:
        """Runs the form on a channel with made-up answers, sending nothing."""
        return await self._call(
            "testForm", FormTestResult, path={"id": form_id}, body=params, request_options=request_options
        )

    async def start_session(
        self,
        form_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[FormSessionStartParams],
    ) -> FormSession:
        """Starts a session of the published form and sends its first question.

        `conversation`, or `channel`, `account` and `to`; the same rules as sending a message apply.
        """
        return await self._call(
            "startFormSession", FormSession, path={"id": form_id}, body=params, request_options=request_options
        )


class AsyncFormSessions(AsyncAPIResource):
    """The runs of the chat forms, one per person and conversation."""

    async def retrieve(self, session_id: str, /, *, request_options: RequestOptions | None = None) -> FormSession:
        return await self._call("getFormSession", FormSession, path={"id": session_id}, request_options=request_options)

    async def cancel(self, session_id: str, /, *, request_options: RequestOptions | None = None) -> FormSession:
        """Ends an active session; nothing is sent."""
        return await self._call(
            "cancelFormSession", FormSession, path={"id": session_id}, request_options=request_options
        )


class AsyncFormResponses(AsyncAPIResource):
    """The answers of the completed chat form sessions, kept 90 days."""

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[FormResponseListParams]
    ) -> AsyncPage[FormResponse]:
        """Pages the responses, newest first; filter with `form`, `contact`, `since` and `until`."""
        return await self._page("listFormResponses", FormResponse, query=params, request_options=request_options)

    async def retrieve(self, response_id: str, /, *, request_options: RequestOptions | None = None) -> FormResponse:
        return await self._call(
            "getFormResponse", FormResponse, path={"id": response_id}, request_options=request_options
        )
