"""Task board: a workspace's tasks for people and hosted agents, their comments and history, and the board's states."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Task,
    TaskActivity,
    TaskActivityListParams,
    TaskComment,
    TaskCommentCreateParams,
    TaskCommentListParams,
    TaskCreateParams,
    TaskListParams,
    TaskMergeParams,
    TaskState,
    TaskStateCreateParams,
    TaskStateList,
    TaskStateListParams,
    TaskStateUpdateParams,
    TaskUpdateParams,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncTasks(AsyncAPIResource):
    """A workspace's task board for people and hosted agents, with comments and history."""

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TaskCreateParams]
    ) -> Task:
        """Creates a task, recorded as created by the key. The state is `state_id`, else the first of
        `state_category`, else the first `todo` state. A `source` that already has an open task answers that task
        with `duplicate: true`."""
        return await self._call("createTask", Task, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TaskListParams]
    ) -> AsyncPage[Task]:
        """Pages the tasks the key sees, newest first; filter by state, assignee, source, parent and `closed`."""
        return await self._page("listTasks", Task, query=params, request_options=request_options)

    async def retrieve(self, task_id: str, /, *, request_options: RequestOptions | None = None) -> Task:
        return await self._call("getTask", Task, path={"id": task_id}, request_options=request_options)

    async def update(
        self, task_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[TaskUpdateParams]
    ) -> Task:
        """Changes the members given (`None` clears one); a done or canceled state closes the task, any other
        reopens it."""
        return await self._call("updateTask", Task, path={"id": task_id}, body=params, request_options=request_options)

    async def delete(self, task_id: str, /, *, request_options: RequestOptions | None = None) -> Task:
        """Deletes the task with its comments and history; its subtasks become tasks of their own. A person's key
        only."""
        return await self._call("deleteTask", Task, path={"id": task_id}, request_options=request_options)

    async def merge(
        self, task_id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[TaskMergeParams]
    ) -> Task:
        """Merges the task into `into`: it is canceled and closed, its comments, subtasks and merged tasks move."""
        return await self._call("mergeTask", Task, path={"id": task_id}, body=params, request_options=request_options)

    async def list_comments(
        self,
        task_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TaskCommentListParams],
    ) -> AsyncPage[TaskComment]:
        """Pages the task's comments, oldest first."""
        return await self._page(
            "listTaskComments", TaskComment, path={"id": task_id}, query=params, request_options=request_options
        )

    async def add_comment(
        self,
        task_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TaskCommentCreateParams],
    ) -> TaskComment:
        """Comments as the key; mentions are written in the text as `<@usr_...>` and `<@agt_...>`."""
        return await self._call(
            "addTaskComment", TaskComment, path={"id": task_id}, body=params, request_options=request_options
        )

    async def list_activity(
        self,
        task_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TaskActivityListParams],
    ) -> AsyncPage[TaskActivity]:
        """Pages the task's append-only history, oldest first: its creation, each change and merges."""
        return await self._page(
            "listTaskActivity", TaskActivity, path={"id": task_id}, query=params, request_options=request_options
        )


class AsyncTaskStates(AsyncAPIResource):
    """The states (columns) of a workspace's task board; only a person's key changes them."""

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TaskStateListParams]
    ) -> TaskStateList:
        """The board's states in order; `workspace_id` is required for an organization key."""
        return await self._call("listTaskStates", TaskStateList, query=params, request_options=request_options)

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[TaskStateCreateParams]
    ) -> TaskState:
        """Adds a state of a category, after the last one unless `position` is given; names are unique on the
        board."""
        return await self._call("createTaskState", TaskState, body=params, request_options=request_options)

    async def update(
        self,
        state_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[TaskStateUpdateParams],
    ) -> TaskState:
        """Renames a state or moves it (`position`); its category stays."""
        return await self._call(
            "updateTaskState", TaskState, path={"id": state_id}, body=params, request_options=request_options
        )

    async def delete(self, state_id: str, /, *, request_options: RequestOptions | None = None) -> TaskState:
        """Deletes a state no task is in; the board keeps at least one state of every category."""
        return await self._call("deleteTaskState", TaskState, path={"id": state_id}, request_options=request_options)
