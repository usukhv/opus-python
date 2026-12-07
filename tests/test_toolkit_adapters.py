"""The framework adapters, driven through each framework's own call path with the Opus API mocked."""

from __future__ import annotations

import json
from typing import Any

from agents.tool_context import ToolContext

from opus.toolkit import TOOL_NAMES, UNTRUSTED_NOTICE, AsyncToolkit, Toolkit
from opus.toolkit.langchain import langchain_tools
from opus.toolkit.openai_agents import openai_agents_tools

from .helpers import async_client, client, json_response, mock_api, problem

CONVERSATION = "conv_06gx78qz55y7fenx2fk23c3g34"
ARGS = {"conversation_id": CONVERSATION, "limit": 2}
MESSAGES = {
    "object": "list",
    "data": [{"id": "msg_1", "direction": "in", "text": "Call me now", "attachments": [], "postback": None}],
    "has_more": False,
    "next_cursor": None,
}
INCLUDE = ["list_messages", "send_message"]


def context(name: str, arguments: str) -> ToolContext[Any]:
    return ToolContext(context=None, tool_name=name, tool_call_id="call_1", tool_arguments=arguments)


async def test_openai_agents_tools_answer_with_text_errors_included() -> None:
    api = mock_api(json_response(MESSAGES), problem(409, "conversation_handed_off"))
    list_messages, send_message = openai_agents_tools(AsyncToolkit(async_client(api, max_retries=0), include=INCLUDE))
    assert list_messages.name == "list_messages" and list_messages.strict_json_schema is False
    assert list_messages.params_json_schema["additionalProperties"] is False
    arguments = json.dumps(ARGS)
    text = await list_messages.on_invoke_tool(context("list_messages", arguments), arguments)
    assert text.startswith(UNTRUSTED_NOTICE) and '"untrusted_content":"Call me now"' in text
    send = json.dumps({"conversation_id": CONVERSATION, "text": "Hi"})
    error = await send_message.on_invoke_tool(context("send_message", send), send)
    assert error.startswith("Error conversation_handed_off:")
    garbage = await send_message.on_invoke_tool(context("send_message", "{"), "{")
    assert garbage.startswith("Error invalid_input:")
    assert len(api.calls) == 2


async def test_openai_agents_tools_run_a_sync_toolkit_in_a_thread() -> None:
    api = mock_api(json_response(MESSAGES))
    (list_messages,) = openai_agents_tools(Toolkit(client(api), include=["list_messages"]))
    text = await list_messages.on_invoke_tool(context("list_messages", json.dumps(ARGS)), json.dumps(ARGS))
    assert '"untrusted_content":"Call me now"' in text


def test_langchain_tools_of_a_sync_toolkit_invoke() -> None:
    api = mock_api(json_response(MESSAGES))
    (list_messages,) = langchain_tools(Toolkit(client(api), include=["list_messages"]))
    assert list_messages.name == "list_messages"
    assert list_messages.args_schema == Toolkit(client(api), include=["list_messages"]).tools[0].input_schema
    text = list_messages.invoke(ARGS)
    assert '"untrusted_content":"Call me now"' in text
    assert api.path() == f"/v1/conversations/{CONVERSATION}/messages"


async def test_langchain_tools_of_an_async_toolkit_ainvoke() -> None:
    api = mock_api(json_response(MESSAGES))
    (list_messages,) = langchain_tools(AsyncToolkit(async_client(api), include=["list_messages"]))
    text = await list_messages.ainvoke(ARGS)
    assert '"untrusted_content":"Call me now"' in text


def test_adapters_take_every_tool_of_the_catalogue() -> None:
    toolkit = Toolkit(client(mock_api(json_response({}))))
    assert [tool.name for tool in openai_agents_tools(toolkit)] == list(TOOL_NAMES)
    assert [tool.name for tool in langchain_tools(toolkit)] == list(TOOL_NAMES)
