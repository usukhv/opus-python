"""Publishing and engagement: posts and the comments under them."""

from __future__ import annotations

from collections.abc import Callable

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Comment,
    CommentListParams,
    CommentTextParams,
    Message,
    Post,
    PostCreateParams,
    PostGroup,
    PostListParams,
    PostUpdateParams,
)
from ..pagination import AsyncPage
from ..poll import poll_until
from ._resource import AsyncAPIResource

FINAL_POST_STATUSES = frozenset({"published", "failed", "deleted"})
"""Statuses after which a post no longer changes by itself. An unknown (newer) status keeps the wait going."""


class AsyncPosts(AsyncAPIResource):
    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[PostCreateParams]
    ) -> PostGroup:
        """Creates one post per account in `account_ids`, published now or at `scheduled_at`.

        Returns the `post_group` the API answered (`202`): its posts are `scheduled` and are published in the
        background. Follow each with `wait_for`, `retrieve` or the `post.published` and `post.failed` webhooks.
        """
        return await self._call("createPost", PostGroup, body=params, request_options=request_options)

    async def retrieve(self, post_id: str, /, *, request_options: RequestOptions | None = None) -> Post:
        return await self._call("getPost", Post, path={"id": post_id}, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[PostListParams]
    ) -> AsyncPage[Post]:
        """Pages the posts; filter with `workspace_id`, `account_id` and `status`."""
        return await self._page("listPosts", Post, query=params, request_options=request_options)

    async def update(
        self, post_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[PostUpdateParams]
    ) -> Post:
        return await self._call("updatePost", Post, path={"id": post_id}, body=params, request_options=request_options)

    async def delete(self, post_id: str, /, *, request_options: RequestOptions | None = None) -> Post:
        """Cancels a scheduled post or removes a published one; answers with the post as `status: deleted`."""
        return await self._call("deletePost", Post, path={"id": post_id}, request_options=request_options)

    async def wait_for(
        self,
        post_id: str,
        /,
        *,
        timeout: float | None = None,
        poll_interval: float | None = None,
        until: Callable[[Post], bool] | None = None,
        initial: Post | None = None,
    ) -> Post:
        """Polls the post until it is `published`, `failed` or `deleted`.

        A failed post is returned, not raised: check `status` and `last_error`. A post scheduled for later stays
        `scheduled` until its time, so set `timeout` (seconds) accordingly; raises `OpusWaitTimeoutError` when it
        runs out. `initial` is the post as already known (one of `create`'s `posts`), to skip the first request.
        """

        async def load() -> Post:
            return await self.retrieve(post_id)

        return await poll_until(
            load,
            lambda post: post.status in FINAL_POST_STATUSES,
            lambda post: f"post {post_id} (status {post.status})",
            initial=initial,
            timeout=timeout,
            poll_interval=poll_interval,
            until=until,
        )


class AsyncComments(AsyncAPIResource):
    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[CommentListParams]
    ) -> AsyncPage[Comment]:
        """Pages the comments; filter with `workspace_id`, `account_id`, `post_provider_id` and `include_hidden`."""
        return await self._page("listComments", Comment, query=params, request_options=request_options)

    async def retrieve(self, comment_id: str, /, *, request_options: RequestOptions | None = None) -> Comment:
        return await self._call("getComment", Comment, path={"id": comment_id}, request_options=request_options)

    async def reply(
        self,
        comment_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[CommentTextParams],
    ) -> Comment:
        """Answers the comment in public, as the connected account; returns the new reply."""
        return await self._call(
            "replyToComment", Comment, path={"id": comment_id}, body=params, request_options=request_options
        )

    async def private_reply(
        self,
        comment_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[CommentTextParams],
    ) -> Message:
        """Answers the commenter in a private message; returns that message."""
        return await self._call(
            "sendPrivateReply", Message, path={"id": comment_id}, body=params, request_options=request_options
        )

    async def hide(self, comment_id: str, /, *, request_options: RequestOptions | None = None) -> Comment:
        return await self._call("hideComment", Comment, path={"id": comment_id}, request_options=request_options)

    async def unhide(self, comment_id: str, /, *, request_options: RequestOptions | None = None) -> Comment:
        return await self._call("unhideComment", Comment, path={"id": comment_id}, request_options=request_options)

    async def delete(self, comment_id: str, /, *, request_options: RequestOptions | None = None) -> Comment:
        """Deletes the comment on the platform; answers with it and its `deleted_at`."""
        return await self._call("deleteComment", Comment, path={"id": comment_id}, request_options=request_options)
