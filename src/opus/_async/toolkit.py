"""The Opus API as agent tools, run through the client so every check stays on the server."""

from __future__ import annotations

import copy
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from .._base import RequestOptions
from .._tool_spec import ToolDefinition
from .._toolcore import FixedInput, ToolResult, build_request, error_result, failure_result, success_result
from .._toolselect import KeyContext, SelectedTool, SendMode, select_tools

if TYPE_CHECKING:
    from .client import AsyncOpus


class AsyncTool:
    """One tool, ready for an agent framework: what the model sees, and `call` to run it through the client."""

    def __init__(self, client: AsyncOpus, selected: SelectedTool) -> None:
        self._client = client
        self.definition: ToolDefinition = selected.definition
        self._fixed: tuple[FixedInput, ...] = selected.fixed
        self.name = self.definition.name
        self.title = self.definition.title
        self.description = self.definition.description
        """Written for the model: what the tool does and what it returns."""
        self.input_schema: dict[str, Any] = copy.deepcopy(dict(self.definition.input_schema))
        """A self-contained JSON Schema (2020-12) object, `additionalProperties: false`."""
        takes_key = any(item.location == "header" for item in self.definition.inputs)
        # A read, or a write the API deduplicates by its Idempotency-Key, may be repeated; any other write is sent once.
        self._repeatable = self.definition.operation.method == "GET" or self.definition.read_only or takes_key

    async def call(self, args: object = None) -> ToolResult:
        """Runs the tool: one request to its operation with the client's key.

        A failure is a result (`ok` False) with the API's code, hint and docs link, for the model to act on; only
        a bug raises.
        """
        try:
            request = build_request(self.definition, args, self._fixed)
            options: RequestOptions = {}
            if request.idempotency_key is not None:
                options["idempotency_key"] = request.idempotency_key
            if not self._repeatable:
                options["max_retries"] = 0
            body = await self._client.request(
                request.method,
                request.path,
                query=request.query,
                body=request.body,
                request_options=options,
            )
            return success_result(body, self.definition.untrusted)
        except Exception as error:
            # failure_result raises again what is not the model's to handle (a bug).
            return failure_result(error)


class AsyncToolkit:
    """The Opus API as agent tools: the catalogue the Opus MCP server serves (OpenAPI `x-opus-tool`), executed
    through the client, so every check (scope, workspace, accounts, caps, handoff, kill switch) stays on the server.

        toolkit = await AsyncToolkit.for_key(opus, mode="suggest")
        result = await toolkit.call("get_conversation_context", {"conversation_id": "conv_..."})

    Results wrap what end users wrote in `{"untrusted_content": ...}`, as the MCP server does.
    """

    def __init__(
        self,
        client: AsyncOpus,
        *,
        include: Sequence[str] | None = None,
        exclude: Sequence[str] | None = None,
        read_only: bool = False,
        mode: SendMode = "send",
        key: KeyContext | None = None,
    ) -> None:
        """A toolkit filtered by the options alone; no request is made.

        include: only these tools. exclude: never these. read_only: only the tools that change nothing.
        mode: `suggest` turns `send_message` into drafts and leaves out the tools that send without a draft form.
        key: only the tools this key may call, narrowed to its workspace and accounts (see `for_key`).
        """
        self.mode: SendMode = mode
        selected = select_tools(include=include, exclude=exclude, read_only=read_only, mode=mode, key=key)
        self.tools: list[AsyncTool] = [AsyncTool(client, item) for item in selected]
        self._by_name = {tool.name: tool for tool in self.tools}

    @classmethod
    async def for_key(
        cls,
        client: AsyncOpus,
        *,
        include: Sequence[str] | None = None,
        exclude: Sequence[str] | None = None,
        read_only: bool = False,
        mode: SendMode | None = None,
    ) -> AsyncToolkit:
        """A toolkit of the tools the client's key may call (`GET /v1/me`), narrowed to its workspace and accounts.

        A key with `message_mode: suggest` gets suggest mode; asking such a key for `mode="send"` raises ValueError.
        """
        me = await client.me.retrieve()
        key = KeyContext.of(me.key)
        suggest_only = key.message_mode == "suggest"
        if suggest_only and mode == "send":
            raise ValueError('This key only suggests (message_mode: suggest): use mode "suggest" or leave mode out.')
        chosen: SendMode = mode or ("suggest" if suggest_only else "send")
        return cls(client, include=include, exclude=exclude, read_only=read_only, mode=chosen, key=key)

    def get(self, name: str) -> AsyncTool | None:
        """The tool named `name`, if the toolkit offers it."""
        return self._by_name.get(name)

    async def call(self, name: str, args: object = None) -> ToolResult:
        """Runs the tool named `name`; a name the toolkit does not offer is an `unknown_tool` result."""
        tool = self._by_name.get(name)
        if tool is None:
            offered = ", ".join(self._by_name)
            message = f'no tool named "{name}"; the tools are {offered}'
            return error_result({"code": "unknown_tool", "message": message, "retryable": False})
        return await tool.call(args)
