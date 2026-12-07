"""The Opus toolkit as LangChain tools.

    from opus import Opus
    from opus.toolkit import Toolkit
    from opus.toolkit.langchain import langchain_tools

    tools = langchain_tools(Toolkit.for_key(Opus()))
    model_with_tools = model.bind_tools(tools)

Needs `langchain-core`, which the SDK does not depend on: install it yourself or with `opus-sdk[langchain]`. A tool
of a sync `Toolkit` runs with `invoke` (and `ainvoke`, in a worker thread); a tool of an `AsyncToolkit` only with
`ainvoke`. LangChain does not check arguments against a JSON schema given as a dict: the toolkit refuses arguments
the tool does not take, and the API checks the rest. The model reads the text the Opus MCP server returns.
"""

from __future__ import annotations

import copy
from typing import Any

from langchain_core.tools import StructuredTool

from .._async.toolkit import AsyncTool, AsyncToolkit
from .._sync.toolkit import Tool, Toolkit


def langchain_tool(tool: AsyncTool | Tool) -> StructuredTool:
    """One Opus tool as a LangChain structured tool."""
    schema = copy.deepcopy(tool.input_schema)
    if isinstance(tool, AsyncTool):
        async_tool = tool

        async def arun(**kwargs: Any) -> str:
            return (await async_tool.call(kwargs)).text

        return StructuredTool.from_function(
            coroutine=arun, name=tool.name, description=tool.description, args_schema=schema
        )
    sync_tool = tool

    def run(**kwargs: Any) -> str:
        return sync_tool.call(kwargs).text

    return StructuredTool.from_function(func=run, name=tool.name, description=tool.description, args_schema=schema)


def langchain_tools(toolkit: AsyncToolkit | Toolkit) -> list[StructuredTool]:
    """Every tool of the toolkit, for `bind_tools` or an agent's `tools`."""
    return [langchain_tool(tool) for tool in toolkit.tools]
