"""The tool catalogue is fresh against the MCP server's (`mcp -tools`) and agrees with the operation map."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

from opus._generated.operations import OPERATIONS
from opus.toolkit import DIRECT_SEND_TOOLS, TOOL_DEFINITIONS, TOOL_NAMES, UNTRUSTED_KEY, UNTRUSTED_NOTICE

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PACKAGE_ROOT.parent.parent


def _load_script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"opus_scripts_{name}", PACKAGE_ROOT / "scripts" / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


generate_tools = _load_script("generate_tools")

# Without Go (and without OPUS_TOOLS_FILE and OPUS_OPENAPI_FILE) the catalogue cannot be read. Locally that skips the
# check; in CI it fails, so a stale src/opus/_generated/tools.py never merges.
FROM_FILES = bool(os.environ.get("OPUS_TOOLS_FILE") and os.environ.get("OPUS_OPENAPI_FILE")) or (
    generate_tools.PUBLIC_TOOLS_FILE.exists() and (PACKAGE_ROOT / "openapi" / "openapi.json").exists()
)
CAN_GENERATE = FROM_FILES or generate_tools.has_go()


def test_ci_can_read_the_tool_catalogue() -> None:
    if os.environ.get("CI"):
        assert CAN_GENERATE, "CI needs Go (or OPUS_TOOLS_FILE and OPUS_OPENAPI_FILE) to check _generated/tools.py"


@pytest.mark.skipif(not CAN_GENERATE, reason="needs Go, or OPUS_TOOLS_FILE and OPUS_OPENAPI_FILE")
def test_tool_catalogue_matches_what_the_mcp_server_serves() -> None:
    content = generate_tools.render_tools(generate_tools.load_tools(), generate_tools.load_spec())
    committed = generate_tools.TOOLS_FILE.read_text(encoding="utf-8")
    assert committed == content, "src/opus/_generated/tools.py is stale; run `uv run python scripts/generate_tools.py`"


def test_tool_catalogue_names_every_tool_once_in_order() -> None:
    assert [tool.name for tool in TOOL_DEFINITIONS] == list(TOOL_NAMES)
    assert sorted(TOOL_NAMES) == list(TOOL_NAMES)


def test_tool_catalogue_points_each_tool_at_an_operation_of_the_sdk() -> None:
    for tool in TOOL_DEFINITIONS:
        op = OPERATIONS.get(tool.operation.id)  # type: ignore[call-overload]
        assert op is not None, f"{tool.name}: {tool.operation.id} is not in the operation map"
        assert (op.method, op.path) == (tool.operation.method, tool.operation.path)
        takes_key = any(item.location == "header" for item in tool.inputs)
        assert takes_key == op.idempotency_key, f"{tool.name} and its operation disagree on Idempotency-Key"


def test_tool_catalogue_describes_each_input_in_a_closed_schema() -> None:
    for tool in TOOL_DEFINITIONS:
        assert tool.input_schema["type"] == "object"
        assert tool.input_schema["additionalProperties"] is False
        assert sorted(tool.input_schema.get("properties", {})) == sorted(item.name for item in tool.inputs)


TYPESCRIPT_TOOLS = PACKAGE_ROOT.parent / "typescript" / "src" / "generated" / "tools.ts"


# The public Python repository has no TypeScript SDK; Opus's main repository runs this check.
@pytest.mark.skipif(not TYPESCRIPT_TOOLS.exists(), reason="needs the TypeScript SDK next to this one")
def test_tool_catalogue_is_the_same_as_the_typescript_sdk() -> None:
    typescript = TYPESCRIPT_TOOLS.read_text(encoding="utf-8")
    block = typescript.split("export const TOOL_DEFINITIONS: readonly ToolDefinition[] = ", 1)[1]
    definitions = json.loads(block.split(";\n", 1)[0])
    assert [d["name"] for d in definitions] == list(TOOL_NAMES)
    for ours, theirs in zip(TOOL_DEFINITIONS, definitions, strict=True):
        assert ours.description == theirs["description"]
        assert dict(ours.input_schema) == theirs["inputSchema"]
        assert list(ours.untrusted) == theirs["untrusted"]
        assert ours.scope == theirs["scope"]


def test_direct_send_tools_are_writes_that_reach_a_platform() -> None:
    by_name = {tool.name: tool for tool in TOOL_DEFINITIONS}
    for name in DIRECT_SEND_TOOLS:
        assert by_name[name].open_world
        assert not by_name[name].read_only


def _go_constant(source: str, name: str, values: dict[str, str]) -> str:
    """The value of a Go constant made of string literals and other constants' names, joined by `+`."""
    start = source.index(f"\t{name} = ")
    expression = source[start + len(name) + 4 : source.index("\n\n", start)]
    parts = []
    for part in (piece.strip() for piece in expression.split("+")):
        if part.startswith("`"):
            parts.append(part[1:-1])
        elif part.startswith('"'):
            parts.append(json.loads(part))
        else:
            parts.append(values[part])
    return "".join(parts)


RESULT_GO = REPO_ROOT / "services" / "api" / "internal" / "mcpserver" / "result.go"


# The public SDK repository has no server source; the private repository's CI runs this check.
@pytest.mark.skipif(not RESULT_GO.exists(), reason="needs the MCP server's source (private repository)")
def test_untrusted_content_is_wrapped_with_the_mcp_servers_key_and_notice() -> None:
    source = RESULT_GO.read_text(encoding="utf-8")
    key = _go_constant(source, "untrustedKey", {})
    assert key == UNTRUSTED_KEY
    assert _go_constant(source, "untrustedNotice", {"untrustedKey": key}) == UNTRUSTED_NOTICE
    assert re.search(r"\bdata\b", UNTRUSTED_NOTICE)
