"""The Opus toolkit as OpenAI Agents SDK function tools.

    from agents import Agent
    from opus import AsyncOpus
    from opus.toolkit import AsyncToolkit
    from opus.toolkit.openai_agents import openai_agents_tools

    toolkit = await AsyncToolkit.for_key(AsyncOpus())
    agent = Agent(name="Support", instructions=..., tools=openai_agents_tools(toolkit))

Needs `openai-agents`, which the SDK does not depend on: install it yourself or with `opus-sdk[openai-agents]`.
The tools are not strict (`strict_json_schema=False`): the catalogue has optional inputs, which OpenAI's strict mode
does not allow. The model reads the text the Opus MCP server returns; an API error is that text too, never an
exception. A sync `Toolkit` runs each call in a worker thread.
"""

from __future__ import annotations

import asyncio
import copy
import json
from typing import Any

from agents import FunctionTool
from agents.tool_context import ToolContext

from .._async.toolkit import AsyncTool, AsyncToolkit
from .._sync.toolkit import Tool, Toolkit
from .._toolcore import ToolArgumentError, ToolResult, failure_result


def _arguments(text: str) -> object:
    if text.strip() == "":
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise ToolArgumentError(None, "the arguments must be a JSON object") from error


def openai_agents_tool(tool: AsyncTool | Tool) -> FunctionTool:
    """One Opus tool as an OpenAI Agents function tool."""

    async def invoke(_context: ToolContext[Any], arguments: str) -> str:
        try:
            args = _arguments(arguments)
        except ToolArgumentError as error:
            return failure_result(error).text
        result: ToolResult
        if isinstance(tool, AsyncTool):
            result = await tool.call(args)
        else:
            result = await asyncio.to_thread(tool.call, args)
        return result.text

    return FunctionTool(
        name=tool.name,
        description=tool.description,
        params_json_schema=copy.deepcopy(tool.input_schema),
        on_invoke_tool=invoke,
        strict_json_schema=False,
    )


def openai_agents_tools(toolkit: AsyncToolkit | Toolkit) -> list[FunctionTool]:
    """Every tool of the toolkit, for an `Agent`'s `tools`."""
    return [openai_agents_tool(tool) for tool in toolkit.tools]
