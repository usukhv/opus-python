"""The shape of a tool definition. The definitions themselves are in `_generated/tools.py`, generated from the tool
catalogue the Opus MCP server serves (OpenAPI `x-opus-tool`)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from ._base import HttpMethod

ToolInputLocation = Literal["path", "query", "body", "header"]


@dataclass(frozen=True)
class ToolOperation:
    """The API operation behind a tool; `path` is under the client's base URL (which ends in /v1)."""

    id: str
    method: HttpMethod
    path: str
    has_body: bool


@dataclass(frozen=True)
class ToolInput:
    """One argument of a tool and where it goes in the request."""

    name: str
    """The argument's name in the tool's input schema."""
    location: ToolInputLocation
    key: str
    """The name in the API request: the path or query parameter, the body member or the header."""
    required: bool
    ref: Literal["account", "workspace"] | None
    """What the input names, when the server narrows it for restricted keys."""


@dataclass(frozen=True)
class ToolDefinition:
    """One tool of the catalogue: the same definition the Opus MCP server serves."""

    name: str
    title: str
    description: str
    """Written for the model: what the tool does and what it returns."""
    operation: ToolOperation
    scope: str | None
    """The fine scope the operation requires; None when any valid key may call it."""
    organization_key: bool
    """Keys restricted to a workspace or to accounts are refused."""
    all_accounts_key: bool
    """Keys restricted to accounts are refused."""
    publisher_only: bool
    """Keys with `publish_mode: draft` are refused."""
    read_only: bool
    destructive: bool
    idempotent: bool
    open_world: bool
    input_schema: Mapping[str, Any]
    """A self-contained JSON Schema (2020-12) object of the arguments. Do not change it: copy it."""
    inputs: tuple[ToolInput, ...]
    defaults: Mapping[str, Any]
    """Sent for arguments the caller leaves out."""
    untrusted: tuple[str, ...]
    """Paths in the answer whose values end users or third parties wrote (`a[].b` walks an array)."""

    def input(self, name: str) -> ToolInput | None:
        """The input named `name`, if the tool has it."""
        return next((item for item in self.inputs if item.name == name), None)
