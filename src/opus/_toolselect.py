"""Which tools a toolkit offers. The rules for a key are the MCP server's (services/api/internal/mcpserver/catalog.go)
and decide only what is listed: every call still goes to the API with the client's key, and the API decides."""

from __future__ import annotations

import copy
import dataclasses
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from ._generated.tools import IMPLIED_SCOPES, LEGACY_SCOPE_GRANTS, TOOL_DEFINITIONS, TOOL_NAMES
from ._tool_spec import ToolDefinition
from ._toolcore import FixedInput

SendMode = Literal["send", "suggest"]
"""`send` messages go out; `suggest` every message the toolkit sends is a draft a person approves."""

DIRECT_SEND_TOOLS: tuple[str, ...] = ("reply_to_comment", "send_sms", "send_otp")
"""The tools that send at once, without a draft form: the API refuses them to a suggest-only key (`suggest_only_key`),
and a suggest-mode toolkit does not offer them."""

AGENT_DENIED = ("keys:write",)
"""The fine scopes an agent key never has, whatever it stores (`KeyKind` in the API reference)."""

SUGGEST_NOTE = (
    " This toolkit is in suggest mode: every message is stored as a draft (status draft) that a person approves or "
    "rejects; nothing reaches the person until then."
)


@dataclass(frozen=True)
class KeyContext:
    """What the toolkit reads of a key: the `key` of `GET /v1/me`."""

    scopes: tuple[str, ...]
    kind: str | None = None
    workspace_id: str | None = None
    account_ids: tuple[str, ...] | None = None
    publish_mode: str | None = None
    message_mode: str | None = None

    @classmethod
    def of(cls, key: Any) -> KeyContext:
        """From the `key` of `opus.me.retrieve()` (a model) or a mapping with the same members."""

        def get(name: str) -> Any:
            return key.get(name) if isinstance(key, dict) else getattr(key, name, None)

        accounts = get("account_ids")
        return cls(
            scopes=tuple(str(scope) for scope in get("scopes") or ()),
            kind=get("kind"),
            workspace_id=get("workspace_id"),
            account_ids=None if accounts is None else tuple(str(a) for a in accounts),
            publish_mode=get("publish_mode"),
            message_mode=get("message_mode"),
        )


@dataclass(frozen=True)
class SelectedTool:
    """A tool as a toolkit offers it: its definition, maybe narrowed, and the inputs it fixes."""

    definition: ToolDefinition
    fixed: tuple[FixedInput, ...] = ()


def grants_of(key: KeyContext) -> set[str]:
    """The fine scopes a key has: legacy scopes expanded, implied scopes added, as the API checks a request."""
    grants: set[str] = set()
    for stored in key.scopes:
        for fine in LEGACY_SCOPE_GRANTS.get(stored, (stored,)):
            for scope in (fine, *IMPLIED_SCOPES.get(fine, ())):
                if not (key.kind == "agent" and scope in AGENT_DENIED):
                    grants.add(scope)
    return grants


def _visible(tool: ToolDefinition, key: KeyContext, grants: set[str]) -> bool:
    if tool.scope is not None and tool.scope not in grants:
        return False
    account_key, workspace_key = key.account_ids is not None, key.workspace_id is not None
    if tool.organization_key and (account_key or workspace_key):
        return False
    if tool.all_accounts_key and account_key:
        return False
    return not (tool.publisher_only and key.publish_mode == "draft")


def _with_accounts(prop: dict[str, Any], ids: Sequence[str]) -> dict[str, Any]:
    if isinstance(prop.get("items"), dict):
        return {**prop, "items": _with_accounts(prop["items"], ids)}
    return {**prop, "enum": list(ids)}


def _with_inputs(
    tool: ToolDefinition, keep: Callable[[str], bool], edit: Callable[[str, dict[str, Any]], dict[str, Any]]
) -> ToolDefinition:
    """A copy of the definition with only the kept inputs, each property passed through `edit`."""
    schema = copy.deepcopy(dict(tool.input_schema))
    properties: dict[str, Any] = schema.get("properties", {})
    inputs = tuple(item for item in tool.inputs if keep(item.name))
    schema["properties"] = {item.name: edit(item.name, properties.get(item.name, {})) for item in inputs}
    if isinstance(schema.get("required"), list):
        schema["required"] = [name for name in schema["required"] if keep(name)]
    return dataclasses.replace(tool, inputs=inputs, input_schema=schema)


def _narrow(tool: ToolDefinition, key: KeyContext) -> ToolDefinition:
    """Shows a restricted key what it can name: its accounts, and no workspace input when it is bound to one."""
    accounts, bound = key.account_ids, key.workspace_id is not None
    if accounts is None and not bound:
        return tool
    by_name = {item.name: item for item in tool.inputs}

    def keep(name: str) -> bool:
        item = by_name.get(name)
        return not (item is not None and item.ref == "workspace" and bound and not item.required)

    def edit(name: str, prop: dict[str, Any]) -> dict[str, Any]:
        item = by_name.get(name)
        return _with_accounts(prop, accounts) if item and item.ref == "account" and accounts is not None else prop

    return _with_inputs(tool, keep, edit)


def _suggest(tool: ToolDefinition) -> SelectedTool:
    """In suggest mode `send_message` stores a draft: its `mode` is fixed, and the model is told."""
    mode = tool.input("mode")
    if mode is None:
        return SelectedTool(tool)
    definition = _with_inputs(tool, lambda name: name != "mode", lambda _, prop: prop)
    definition = dataclasses.replace(definition, description=tool.description + SUGGEST_NOTE)
    return SelectedTool(definition, (FixedInput(mode, "suggest"),))


def _check_names(names: Iterable[str] | None, option: str) -> None:
    for name in names or ():
        if name not in TOOL_NAMES:
            raise ValueError(f'{option}: there is no tool named "{name}"; the tools are {", ".join(TOOL_NAMES)}')


def select_tools(
    *,
    include: Sequence[str] | None = None,
    exclude: Sequence[str] | None = None,
    read_only: bool = False,
    mode: SendMode = "send",
    key: KeyContext | None = None,
) -> list[SelectedTool]:
    """The tools of the catalogue that pass the options, in catalogue order. Unknown names raise ValueError."""
    _check_names(include, "include")
    _check_names(exclude, "exclude")
    suggest = mode == "suggest"
    direct = [name for name in include or () if name in DIRECT_SEND_TOOLS]
    if suggest and direct:
        names = ", ".join(direct)
        raise ValueError(f"include: {names} send at once without a draft, which suggest mode does not allow")
    grants = grants_of(key) if key is not None else set()
    selected: list[SelectedTool] = []
    for tool in TOOL_DEFINITIONS:
        skip = (
            (include is not None and tool.name not in include)
            or (exclude is not None and tool.name in exclude)
            or (read_only and not tool.read_only)
            or (suggest and tool.name in DIRECT_SEND_TOOLS)
            or (key is not None and not _visible(tool, key, grants))
        )
        if skip:
            continue
        narrowed = _narrow(tool, key) if key is not None else tool
        selected.append(_suggest(narrowed) if suggest else SelectedTool(narrowed))
    return selected
