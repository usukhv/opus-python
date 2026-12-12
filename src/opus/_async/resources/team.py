"""Team chat: the people and hosted agents of a workspace talking in channels, threads and direct messages."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    DigestSubscription,
    DigestSubscriptionCreateParams,
    DigestSubscriptionListParams,
    DigestSubscriptionUpdateParams,
    TeamCardChooseParams,
    TeamChannel,
    TeamChannelCreateParams,
    TeamChannelListParams,
    TeamChannelMember,
    TeamChannelMemberAddParams,
    TeamChannelMemberList,
    TeamChannelReadParams,
    TeamChannelUpdateParams,
    TeamMemberList,
    TeamMemberListParams,
    TeamMention,
    TeamMentionListParams,
    TeamMessage,
    TeamMessageCreateParams,
    TeamMessageListParams,
    TeamMessageUpdateParams,
    TeamReaction,
    TeamReactionAddParams,
    TeamReplyListParams,
)
from ..pagination import AsyncPage
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource


class AsyncTeamMembers(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TeamMemberListParams]
    ) -> TeamMemberList:
        """Who takes part in a workspace's team chat: its people, then its hosted agents. Their ids open a direct
        message, join a channel or mention someone (`<@usr_...>`, `<@agt_...>`); `workspace_id` is required for an
        organization key."""
        return await self._call("listTeamMembers", TeamMemberList, query=params, request_options=request_options)


class AsyncTeamChannels(AsyncAPIResource):
    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TeamChannelCreateParams]
    ) -> TeamChannel:
        """Creates a public or private channel with a `name` unique in the workspace, or opens a direct message
        (`kind="dm"`) with `members`; a direct message the same people already have is answered as it is."""
        return await self._call("createTeamChannel", TeamChannel, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TeamChannelListParams]
    ) -> AsyncPage[TeamChannel]:
        """Pages the channels the key sees, newest first; filter by `workspace_id`, `kind` and `include_archived`."""
        return await self._page("listTeamChannels", TeamChannel, query=params, request_options=request_options)

    async def retrieve(self, channel_id: str, /, *, request_options: RequestOptions | None = None) -> TeamChannel:
        return await self._call("getTeamChannel", TeamChannel, path={"id": channel_id}, request_options=request_options)

    async def update(
        self,
        channel_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamChannelUpdateParams],
    ) -> TeamChannel:
        """Renames a channel, sets its `topic` (empty clears it) or archives it; a direct message takes only
        `archived`."""
        return await self._call(
            "updateTeamChannel", TeamChannel, path={"id": channel_id}, body=params, request_options=request_options
        )

    async def list_members(
        self, channel_id: str, /, *, request_options: RequestOptions | None = None
    ) -> TeamChannelMemberList:
        """The people and hosted agents that are members of the channel, oldest first."""
        return await self._call(
            "listTeamChannelMembers", TeamChannelMemberList, path={"id": channel_id}, request_options=request_options
        )

    async def add_member(
        self,
        channel_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamChannelMemberAddParams],
    ) -> TeamChannelMember:
        """Adds a person (`usr_...`) or a hosted agent (`agt_...`) of the workspace; the caller's own id joins."""
        return await self._call(
            "addTeamChannelMember",
            TeamChannelMember,
            path={"id": channel_id},
            body=params,
            request_options=request_options,
        )

    async def remove_member(
        self, channel_id: str, member: str, /, *, request_options: RequestOptions | None = None
    ) -> TeamChannelMember:
        """Removes a person or a hosted agent (the caller's own id leaves) and answers with the member it was."""
        return await self._call(
            "removeTeamChannelMember",
            TeamChannelMember,
            path={"id": channel_id, "member": member},
            request_options=request_options,
        )

    async def mark_read(
        self,
        channel_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamChannelReadParams],
    ) -> TeamChannelMember:
        """Moves the caller's read marker forward, to `message_id` or else to the newest root; `unread_count` on the
        channel list then counts the roots others posted after it. The caller is a person's or a hosted agent's key
        that is a member of the channel."""
        return await self._call(
            "markTeamChannelRead",
            TeamChannelMember,
            path={"id": channel_id},
            body=params,
            request_options=request_options,
        )


class AsyncTeamMessages(AsyncAPIResource):
    async def create(
        self,
        channel_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamMessageCreateParams],
    ) -> TeamMessage:
        """Posts a message to a channel as the key (a person, a hosted agent or the key itself); mentions are written
        in the text as `<@usr_...>` and `<@agt_...>`, and `thread_id` makes it a reply."""
        return await self._call(
            "postTeamMessage", TeamMessage, path={"id": channel_id}, body=params, request_options=request_options
        )

    async def list(
        self,
        channel_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamMessageListParams],
    ) -> AsyncPage[TeamMessage]:
        """Pages the roots of a channel, newest first; read a thread with `list_replies`."""
        return await self._page(
            "listTeamMessages", TeamMessage, path={"id": channel_id}, query=params, request_options=request_options
        )

    async def retrieve(self, message_id: str, /, *, request_options: RequestOptions | None = None) -> TeamMessage:
        """One message with its text and mentions; `team_message.*` events never carry the text."""
        return await self._call("getTeamMessage", TeamMessage, path={"id": message_id}, request_options=request_options)

    async def update(
        self,
        message_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamMessageUpdateParams],
    ) -> TeamMessage:
        """Replaces the text (and the links, when `attachments` is sent) of a message the key wrote."""
        return await self._call(
            "editTeamMessage", TeamMessage, path={"id": message_id}, body=params, request_options=request_options
        )

    async def delete(self, message_id: str, /, *, request_options: RequestOptions | None = None) -> TeamMessage:
        """Deletes a message the key wrote; a root with replies stays as the thread's placeholder."""
        return await self._call(
            "deleteTeamMessage", TeamMessage, path={"id": message_id}, request_options=request_options
        )

    async def choose(
        self,
        message_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamCardChooseParams],
    ) -> TeamMessage:
        """Chooses an option of an agent's decision card, as a person; an option with an action is approved."""
        return await self._call(
            "chooseTeamCard", TeamMessage, path={"id": message_id}, body=params, request_options=request_options
        )

    async def add_reaction(
        self,
        message_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamReactionAddParams],
    ) -> TeamReaction:
        """Adds the key's reaction (`ack`, `done`, `question`, `thumbs_up`, `thumbs_down`, `eyes`); one given
        already is answered as it is."""
        return await self._call(
            "addTeamReaction", TeamReaction, path={"id": message_id}, body=params, request_options=request_options
        )

    async def remove_reaction(
        self, message_id: str, name: str, /, *, request_options: RequestOptions | None = None
    ) -> TeamReaction:
        """Removes the key's own reaction of this name and answers with it."""
        return await self._call(
            "removeTeamReaction",
            TeamReaction,
            path={"id": message_id, "name": name},
            request_options=request_options,
        )

    async def list_replies(
        self,
        message_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TeamReplyListParams],
    ) -> AsyncPage[TeamMessage]:
        """Pages the replies of a thread, oldest first; `message_id` is the root or any reply."""
        return await self._page(
            "listTeamReplies", TeamMessage, path={"id": message_id}, query=params, request_options=request_options
        )


class AsyncTeamMentions(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TeamMentionListParams]
    ) -> AsyncPage[TeamMention]:
        """Pages the mentions in the channels the key sees, newest first; `mentioned` defaults to the caller."""
        return await self._page("listTeamMentions", TeamMention, query=params, request_options=request_options)


class AsyncTeamDigestSubscriptions(AsyncAPIResource):
    """A person's daily digest of a workspace: counts of the last 24 hours (mentions, approvals, tasks,
    conversations) by team chat direct message and email. Only a person's console key subscribes; a person has one
    per workspace."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[DigestSubscriptionCreateParams]
    ) -> DigestSubscription:
        """Subscribes the key's person at `local_time` in `timezone`; `agent_id` adds a paragraph from a hosted
        agent."""
        return await self._call(
            "createDigestSubscription", DigestSubscription, body=params, request_options=request_options
        )

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[DigestSubscriptionListParams]
    ) -> AsyncPage[DigestSubscription]:
        """Pages the subscriptions, newest first: a person's own, everyone's for an owner, an admin or an
        integration key."""
        return await self._page(
            "listDigestSubscriptions", DigestSubscription, query=params, request_options=request_options
        )

    async def retrieve(
        self, subscription_id: str, /, *, request_options: RequestOptions | None = None
    ) -> DigestSubscription:
        return await self._call(
            "getDigestSubscription", DigestSubscription, path={"id": subscription_id}, request_options=request_options
        )

    async def update(
        self,
        subscription_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[DigestSubscriptionUpdateParams],
    ) -> DigestSubscription:
        """Changes the person's own subscription; `agent_id=None` makes it plain."""
        return await self._call(
            "updateDigestSubscription",
            DigestSubscription,
            path={"id": subscription_id},
            body=params,
            request_options=request_options,
        )

    async def delete(
        self, subscription_id: str, /, *, request_options: RequestOptions | None = None
    ) -> DigestSubscription:
        """Deletes the person's own subscription; the answer has `status` `deleted`."""
        return await self._call(
            "deleteDigestSubscription",
            DigestSubscription,
            path={"id": subscription_id},
            request_options=request_options,
        )


class AsyncTeam:
    """`opus.team`: a workspace's team chat of people and hosted agents."""

    def __init__(self, transport: AsyncTransport) -> None:
        self.members = AsyncTeamMembers(transport)
        self.channels = AsyncTeamChannels(transport)
        self.messages = AsyncTeamMessages(transport)
        self.mentions = AsyncTeamMentions(transport)
        self.digest_subscriptions = AsyncTeamDigestSubscriptions(transport)
