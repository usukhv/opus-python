"""opus.toolkit: the Opus API as agent tools, from the same definitions the Opus MCP server serves.

    from opus import AsyncOpus
    from opus.toolkit import AsyncToolkit

    toolkit = await AsyncToolkit.for_key(AsyncOpus(), mode="suggest")
    result = await toolkit.call("get_conversation_context", {"conversation_id": "conv_..."})

`Toolkit` is the same over the sync `Opus` client. The framework adapters `opus.toolkit.openai_agents` and
`opus.toolkit.langchain` turn a toolkit into that framework's tools (extras `opus-sdk[openai-agents]` and
`opus-sdk[langchain]`).
"""

from .._async.toolkit import AsyncTool, AsyncToolkit
from .._generated.tools import IMPLIED_SCOPES, LEGACY_SCOPE_GRANTS, TOOL_DEFINITIONS, TOOL_NAMES, ToolName
from .._sync.toolkit import Tool, Toolkit
from .._tool_spec import ToolDefinition, ToolInput, ToolOperation
from .._toolcore import (
    UNTRUSTED_KEY,
    UNTRUSTED_NOTICE,
    FixedInput,
    ToolArgumentError,
    ToolError,
    ToolRequest,
    ToolResult,
    build_request,
    mark_untrusted,
)
from .._toolselect import DIRECT_SEND_TOOLS, KeyContext, SelectedTool, SendMode, grants_of, select_tools

__all__ = [
    "DIRECT_SEND_TOOLS",
    "IMPLIED_SCOPES",
    "LEGACY_SCOPE_GRANTS",
    "TOOL_DEFINITIONS",
    "TOOL_NAMES",
    "UNTRUSTED_KEY",
    "UNTRUSTED_NOTICE",
    "AsyncTool",
    "AsyncToolkit",
    "FixedInput",
    "KeyContext",
    "SelectedTool",
    "SendMode",
    "Tool",
    "ToolArgumentError",
    "ToolDefinition",
    "ToolError",
    "ToolInput",
    "ToolName",
    "ToolOperation",
    "ToolRequest",
    "ToolResult",
    "Toolkit",
    "build_request",
    "grants_of",
    "mark_untrusted",
    "select_tools",
]
