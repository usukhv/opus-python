"""The inbox: conversations and their messages. Sending is asynchronous: 202 with the message `queued`."""

from __future__ import annotations

import math
from collections.abc import Callable

from typing_extensions import Unpack

from ... import _time
from ..._base import RequestOptions
from ...types import (
    Contact,
    ContactAddTagsParams,
    ContactBulkTag,
    ContactBulkTagParams,
    ContactField,
    ContactFieldCreateParams,
    ContactFieldListParams,
    ContactFieldUpdateParams,
    ContactImport,
    ContactImportCreateParams,
    ContactListParams,
    ContactNote,
    ContactNoteCreateParams,
    ContactNoteListParams,
    ContactSubscriptionList,
    ContactSubscriptionsSetParams,
    ContactUpdateParams,
    Conversation,
    ConversationContext,
    ConversationContextParams,
    ConversationHandoffResult,
    ConversationListParams,
    ConversationOutcome,
    ConversationOutcomeResult,
    ConversationUpdateParams,
    DeletedContact,
    HandoffParams,
    Message,
    MessageApproveParams,
    MessageCreateParams,
    MessageListParams,
    MessageRejectParams,
    MessageSendParams,
    ResolveConversationParams,
    ResumeConversationParams,
    Segment,
    SegmentContactListParams,
    SegmentCreateParams,
    SegmentListParams,
    SegmentUpdateParams,
)
from ..pagination import AsyncPage
from ..poll import DEFAULT_WAIT_TIMEOUT, poll_until
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource

MAX_SERVER_WAIT_SECONDS = 30
"""The largest `wait` the API accepts, in seconds."""

FINAL_MESSAGE_STATUSES = frozenset({"sent", "delivered", "read", "failed", "received"})
"""Statuses after which the send itself is over. An unknown (newer) status keeps the wait going."""


class AsyncConversations(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ConversationListParams]
    ) -> AsyncPage[Conversation]:
        """Pages the conversations; filter with `workspace_id` and `account_id`, order with `sort`."""
        return await self._page("listConversations", Conversation, query=params, request_options=request_options)

    async def retrieve(self, conversation_id: str, /, *, request_options: RequestOptions | None = None) -> Conversation:
        """One conversation; `window.open` says whether a free-form message may be sent now."""
        return await self._call(
            "getConversation", Conversation, path={"id": conversation_id}, request_options=request_options
        )

    async def update(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ConversationUpdateParams],
    ) -> Conversation:
        """Merges `metadata` into the conversation's; a key with an empty value is removed."""
        return await self._call(
            "updateConversation",
            Conversation,
            path={"id": conversation_id},
            body=params,
            request_options=request_options,
        )

    async def mark_read(
        self, conversation_id: str, /, *, request_options: RequestOptions | None = None
    ) -> Conversation:
        return await self._call(
            "markConversationRead", Conversation, path={"id": conversation_id}, request_options=request_options
        )

    async def context(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ConversationContextParams],
    ) -> ConversationContext:
        """What an agent needs before it replies: the conversation, its contact, `capabilities` (what may be sent
        now, and why not), the handoff state and the last `messages` (oldest first; `untrusted` marks what the
        person wrote)."""
        return await self._call(
            "getConversationContext",
            ConversationContext,
            path={"id": conversation_id},
            query=params,
            request_options=request_options,
        )

    async def handoff(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[HandoffParams],
    ) -> ConversationHandoffResult:
        """Hands the conversation to a person: agent keys may not send to it until `paused_until` (24 hours by
        default) or a resume; they may still suggest drafts. Any key that may send may ask for it."""
        return await self._call(
            "handoffConversation",
            ConversationHandoffResult,
            path={"id": conversation_id},
            body=params,
            request_options=request_options,
        )

    async def resume(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ResumeConversationParams],
    ) -> ConversationHandoffResult:
        """Gives the conversation back to the agents (optionally to one agent key). Agent keys may not call it."""
        return await self._call(
            "resumeConversation",
            ConversationHandoffResult,
            path={"id": conversation_id},
            body=params,
            request_options=request_options,
        )

    async def outcome(
        self, conversation_id: str, /, *, request_options: RequestOptions | None = None
    ) -> ConversationOutcome:
        """The conversation's outcome: `open`, `resolved`, `handed_off` or `abandoned`, who set it (`agent`, `human`,
        `rule`), how often it was reopened and, once resolved, the resolve's `note` and `resolution_cost`."""
        return await self._call(
            "getConversationOutcome", ConversationOutcome, path={"id": conversation_id}, request_options=request_options
        )

    async def resolve(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ResolveConversationParams],
    ) -> ConversationOutcomeResult:
        """Marks the conversation resolved (`outcome_by` `agent` for agent keys, `human` for others) and emits
        `conversation.resolved`. The person's next message reopens it."""
        return await self._call(
            "resolveConversation",
            ConversationOutcomeResult,
            path={"id": conversation_id},
            body=params,
            request_options=request_options,
        )

    async def reopen(
        self, conversation_id: str, /, *, request_options: RequestOptions | None = None
    ) -> ConversationOutcomeResult:
        """Opens a resolved or abandoned conversation again, counted in `reopened_count`."""
        return await self._call(
            "reopenConversation",
            ConversationOutcomeResult,
            path={"id": conversation_id},
            request_options=request_options,
        )


class AsyncContactImports(AsyncAPIResource):
    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ContactImportCreateParams]
    ) -> ContactImport:
        """Queues a CSV of contacts; the import is `queued` and finishes in the background."""
        return await self._call("createContactImport", ContactImport, body=params, request_options=request_options)

    async def retrieve(self, import_id: str, /, *, request_options: RequestOptions | None = None) -> ContactImport:
        """The import with its status and report."""
        return await self._call(
            "getContactImport", ContactImport, path={"id": import_id}, request_options=request_options
        )


class AsyncContacts(AsyncAPIResource):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.imports = AsyncContactImports(transport)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ContactListParams]
    ) -> AsyncPage[Contact]:
        """Pages the contacts, across channels. Filter by `q`, `tag`, `channel`, `phone` and `subscribed`."""
        return await self._page("listContacts", Contact, query=params, request_options=request_options)

    async def retrieve(self, contact_id: str, /, *, request_options: RequestOptions | None = None) -> Contact:
        """One contact with its channel identities, tags and custom fields."""
        return await self._call("getContact", Contact, path={"id": contact_id}, request_options=request_options)

    async def update(
        self,
        contact_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ContactUpdateParams],
    ) -> Contact:
        """Merges `metadata` (an empty value removes a key) and sets `fields` (None removes one)."""
        return await self._call(
            "updateContact", Contact, path={"id": contact_id}, body=params, request_options=request_options
        )

    async def add_tags(
        self,
        contact_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ContactAddTagsParams],
    ) -> Contact:
        """Adds tags; a tag the contact has changes nothing."""
        return await self._call(
            "addContactTags", Contact, path={"id": contact_id}, body=params, request_options=request_options
        )

    async def remove_tag(
        self, contact_id: str, tag: str, /, *, request_options: RequestOptions | None = None
    ) -> Contact:
        """Removes one tag; a tag the contact does not have changes nothing."""
        return await self._call(
            "removeContactTag", Contact, path={"id": contact_id, "tag": tag}, request_options=request_options
        )

    async def bulk_tag(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ContactBulkTagParams]
    ) -> ContactBulkTag:
        """Adds and removes tags on the contacts a filter or segment matches, at most 500 of them."""
        return await self._call("bulkTagContacts", ContactBulkTag, body=params, request_options=request_options)

    async def list_subscriptions(
        self, contact_id: str, /, *, request_options: RequestOptions | None = None
    ) -> ContactSubscriptionList:
        """What is recorded about the contact's consent, per channel and topic."""
        return await self._call(
            "listContactSubscriptions",
            ContactSubscriptionList,
            path={"id": contact_id},
            request_options=request_options,
        )

    async def set_subscriptions(
        self,
        contact_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ContactSubscriptionsSetParams],
    ) -> ContactSubscriptionList:
        """Records opt-ins and opt-outs; an SMS opt-out is the organization's SMS opt-out list."""
        return await self._call(
            "setContactSubscriptions",
            ContactSubscriptionList,
            path={"id": contact_id},
            body=params,
            request_options=request_options,
        )

    async def delete(self, contact_id: str, /, *, request_options: RequestOptions | None = None) -> DeletedContact:
        """Deletes the contact and everything Opus keeps of theirs, at once and for good: identities, conversations
        and messages, notes, tags, fields, subscriptions, leads, form answers and the runs about them."""
        return await self._call(
            "deleteContact", DeletedContact, path={"id": contact_id}, request_options=request_options
        )

    async def list_notes(
        self,
        contact_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ContactNoteListParams],
    ) -> AsyncPage[ContactNote]:
        """Pages the notes about the contact that have not expired, newest first."""
        return await self._page(
            "listContactNotes", ContactNote, path={"id": contact_id}, query=params, request_options=request_options
        )

    async def create_note(
        self,
        contact_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ContactNoteCreateParams],
    ) -> ContactNote:
        """Writes a note about the contact (1 to 2000 characters); a person's note is `trusted` unless sent `False`,
        a hosted agent's never is. `source_message_id` ties it to the message it came from."""
        return await self._call(
            "createContactNote", ContactNote, path={"id": contact_id}, body=params, request_options=request_options
        )

    async def delete_note(
        self, contact_id: str, note_id: str, /, *, request_options: RequestOptions | None = None
    ) -> ContactNote:
        """Deletes one note; answers with it as `status: deleted`."""
        return await self._call(
            "deleteContactNote",
            ContactNote,
            path={"id": contact_id, "note_id": note_id},
            request_options=request_options,
        )


class AsyncContactFields(AsyncAPIResource):
    """The schema of the contacts' custom fields."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ContactFieldCreateParams]
    ) -> ContactField:
        return await self._call("createContactField", ContactField, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ContactFieldListParams]
    ) -> AsyncPage[ContactField]:
        return await self._page("listContactFields", ContactField, query=params, request_options=request_options)

    async def retrieve(self, field_id: str, /, *, request_options: RequestOptions | None = None) -> ContactField:
        return await self._call("getContactField", ContactField, path={"id": field_id}, request_options=request_options)

    async def update(
        self,
        field_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ContactFieldUpdateParams],
    ) -> ContactField:
        """Changes the label or adds options to an enum field."""
        return await self._call(
            "updateContactField", ContactField, path={"id": field_id}, body=params, request_options=request_options
        )

    async def delete(self, field_id: str, /, *, request_options: RequestOptions | None = None) -> ContactField:
        """Deletes the field and its values; answers with it as `status: deleted`."""
        return await self._call(
            "deleteContactField", ContactField, path={"id": field_id}, request_options=request_options
        )


class AsyncSegments(AsyncAPIResource):
    """Saved filters of contacts, evaluated when read."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SegmentCreateParams]
    ) -> Segment:
        return await self._call("createSegment", Segment, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[SegmentListParams]
    ) -> AsyncPage[Segment]:
        return await self._page("listSegments", Segment, query=params, request_options=request_options)

    async def retrieve(self, segment_id: str, /, *, request_options: RequestOptions | None = None) -> Segment:
        """The segment with `count`, exact up to 100,000."""
        return await self._call("getSegment", Segment, path={"id": segment_id}, request_options=request_options)

    async def update(
        self,
        segment_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[SegmentUpdateParams],
    ) -> Segment:
        return await self._call(
            "updateSegment", Segment, path={"id": segment_id}, body=params, request_options=request_options
        )

    async def delete(self, segment_id: str, /, *, request_options: RequestOptions | None = None) -> Segment:
        return await self._call("deleteSegment", Segment, path={"id": segment_id}, request_options=request_options)

    async def list_contacts(
        self,
        segment_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[SegmentContactListParams],
    ) -> AsyncPage[Contact]:
        """Pages the contacts the segment matches now."""
        return await self._page(
            "listSegmentContacts", Contact, path={"id": segment_id}, query=params, request_options=request_options
        )


class AsyncMessages(AsyncAPIResource):
    async def approve(
        self,
        message_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessageApproveParams],
    ) -> Message:
        """Sends a draft (`status: draft`): queued as any send, the window rules checked again. `text` replaces a
        text draft's. Agent keys may not approve."""
        query: dict[str, object] = {"wait": params["wait"]} if "wait" in params else {}
        body = {name: value for name, value in params.items() if name != "wait"}
        return await self._call(
            "approveMessage",
            Message,
            path={"id": message_id},
            query=query or None,
            body=body,
            request_options=request_options,
        )

    async def reject(
        self,
        message_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessageRejectParams],
    ) -> Message:
        """Refuses a draft: it stays, `status: rejected`, and is never sent. Agent keys may not reject."""
        return await self._call(
            "rejectMessage", Message, path={"id": message_id}, body=params, request_options=request_options
        )

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[MessageCreateParams]
    ) -> Message:
        """Queues a message on any channel: to a `conversation`, or to a person (`channel`, `account`, `to`; on
        SMS the account may be left out). Channel options go in `channel_data` with its `channel`.

        Returns the message as the API answered (`202`), normally `status: queued`; with `wait` (seconds, up to
        30) the API holds the request until the final state or until the time runs out.
        """
        query: dict[str, object] = {name: params[name] for name in ("wait", "include") if name in params}
        body = {name: value for name, value in params.items() if name not in ("wait", "include")}
        return await self._call(
            "createMessage", Message, query=query or None, body=body, request_options=request_options
        )

    async def send(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessageSendParams],
    ) -> Message:
        """Queues a message to the conversation: exactly one of `text`, `attachment` or `template`.

        Returns the message as the API answered (`202`), normally `status: queued`; the final state arrives
        through the `message.sent` and `message.failed` webhooks, `retrieve` or `wait_for`. With `wait` (seconds,
        up to 30) the API holds the request until the final state or until the time runs out.
        """
        body = {name: value for name, value in params.items() if name != "wait"}
        query = {"wait": params["wait"]} if "wait" in params else None
        return await self._call(
            "sendMessage",
            Message,
            path={"id": conversation_id},
            query=query,
            body=body,
            request_options=request_options,
        )

    async def retrieve(self, message_id: str, /, *, request_options: RequestOptions | None = None) -> Message:
        return await self._call("getMessage", Message, path={"id": message_id}, request_options=request_options)

    async def list(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessageListParams],
    ) -> AsyncPage[Message]:
        """Pages the messages of a conversation."""
        return await self._page(
            "listMessages", Message, path={"id": conversation_id}, query=params, request_options=request_options
        )

    async def wait_for(
        self,
        message_id: str,
        /,
        *,
        timeout: float | None = None,
        poll_interval: float | None = None,
        until: Callable[[Message], bool] | None = None,
        initial: Message | None = None,
    ) -> Message:
        """Polls the message until it is `sent` (or further: `delivered`, `read`) or `failed`.

        A failed message is returned, not raised: check `status` and `last_error`. Raises `OpusWaitTimeoutError`
        when `timeout` (seconds, default 60) runs out. `initial` is the message as already known, to skip the
        first request.
        """

        async def load() -> Message:
            return await self.retrieve(message_id)

        return await poll_until(
            load,
            lambda message: message.status in FINAL_MESSAGE_STATUSES,
            lambda message: f"message {message_id} (status {message.status})",
            initial=initial,
            timeout=timeout,
            poll_interval=poll_interval,
            until=until,
        )

    async def send_and_wait(
        self,
        conversation_id: str,
        /,
        *,
        timeout: float | None = None,
        poll_interval: float | None = None,
        until: Callable[[Message], bool] | None = None,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessageSendParams],
    ) -> Message:
        """`send`, then wait for the final state.

        First on the server (`wait`, by default as long as the API and the timeouts allow), then by polling for
        the rest of `timeout`. `request_options` apply to the send.
        """
        started = _time.monotonic()
        total = DEFAULT_WAIT_TIMEOUT if timeout is None else timeout
        # Keep the held request well inside one attempt's timeout, so it is not abandoned and retried.
        attempt_timeout = (request_options or {}).get("timeout", self._transport.config.timeout)
        server_wait = max(0, math.floor(min(MAX_SERVER_WAIT_SECONDS, total, attempt_timeout / 2)))
        params.setdefault("wait", server_wait)
        message = await self.send(conversation_id, request_options=request_options, **params)
        left = max(0.0, total - (_time.monotonic() - started))
        return await self.wait_for(message.id, timeout=left, poll_interval=poll_interval, until=until, initial=message)
