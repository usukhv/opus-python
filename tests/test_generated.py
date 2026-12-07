"""The generated layers are fresh: `_generated/` against the OpenAPI document, `_sync/` against `_async/`."""

from __future__ import annotations

import importlib.util
import os
import sys
import unicodedata
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from opus._generated.operations import OPERATIONS

PACKAGE_ROOT = Path(__file__).resolve().parent.parent


def _load_script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"opus_scripts_{name}", PACKAGE_ROOT / "scripts" / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


generate = _load_script("generate")
unasync = _load_script("unasync")

# Without Go (and without OPUS_OPENAPI_FILE or the public repository's openapi/openapi.json) the document cannot be
# read. Locally that skips the check; in CI it fails, so a stale src/opus/_generated/ never merges.
CAN_BUNDLE = bool(os.environ.get("OPUS_OPENAPI_FILE")) or generate.PUBLIC_SPEC_FILE.exists() or generate.has_go()


def test_ci_can_bundle_the_openapi_document() -> None:
    if os.environ.get("CI"):
        assert CAN_BUNDLE, "CI needs Go (or OPUS_OPENAPI_FILE) to check src/opus/_generated/ against the document"


@pytest.mark.skipif(not CAN_BUNDLE, reason="needs Go or OPUS_OPENAPI_FILE to bundle the OpenAPI document")
def test_generated_layer_matches_the_openapi_document() -> None:
    files = generate.render(generate.load_spec())
    for name, content in files.items():
        committed = (generate.GENERATED_DIR / name).read_text(encoding="utf-8")
        assert committed == content, (
            f"src/opus/_generated/{name} is stale; run `uv run python scripts/generate.py` in sdks/python"
        )


def test_sync_layer_matches_the_async_code() -> None:
    files = unasync.render()
    on_disk = {path.relative_to(unasync.SYNC_DIR).as_posix() for path in unasync.SYNC_DIR.rglob("*.py")}
    assert on_disk == set(files)
    for name, content in files.items():
        committed = (unasync.SYNC_DIR / name).read_text(encoding="utf-8")
        assert committed == content, (
            f"src/opus/_sync/{name} is stale; run `uv run python scripts/unasync.py` in sdks/python"
        )


def test_sync_layer_has_no_async_left() -> None:
    for path in unasync.SYNC_DIR.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for word in ("async ", "await ", "Async", "asyncio"):
            assert word not in text.split("\n", 2)[-1], f"{path.name} still contains {word!r}"


TYPESCRIPT_GENERATOR = PACKAGE_ROOT.parent / "typescript" / "scripts" / "generate.mjs"


# The public Python repository has no TypeScript SDK; Opus's main repository runs this check.
@pytest.mark.skipif(not TYPESCRIPT_GENERATOR.exists(), reason="needs the TypeScript SDK next to this one")
def test_generator_covers_the_same_tags_as_the_typescript_sdk() -> None:
    typescript = TYPESCRIPT_GENERATOR.read_text(encoding="utf-8")
    block = typescript.split("export const INCLUDED_TAGS = [", 1)[1].split("];", 1)[0]
    tags = [part.strip().strip('"') for part in block.split(",") if part.strip()]
    assert tags == generate.INCLUDED_TAGS


def test_operation_map_marks_pagination_and_idempotency() -> None:
    paginated = sorted(name for name, op in OPERATIONS.items() if op.paginated)
    assert "listAccounts" in paginated
    assert "listWorkspaces" in paginated
    assert all(name.startswith("list") for name in paginated)
    assert "listSmsSenders" not in paginated
    assert OPERATIONS["createWorkspace"].idempotency_key is True
    assert OPERATIONS["revokeApiKey"].idempotency_key is True
    assert OPERATIONS["sendMessage"].idempotency_key is True
    assert OPERATIONS["sendSms"].idempotency_key is True
    assert OPERATIONS["createPost"].idempotency_key is True
    assert OPERATIONS["createApiKey"].idempotency_key is False
    assert OPERATIONS["createWebhookEndpoint"].idempotency_key is False
    assert OPERATIONS["connectTelegramBot"].idempotency_key is False
    assert OPERATIONS["createConnectSession"].idempotency_key is False
    assert all(not op.idempotency_key for op in OPERATIONS.values() if op.method == "GET")
    assert all(not op.path.startswith("/v1") for op in OPERATIONS.values())


def test_reshape_opens_enums_and_drops_validation_keywords() -> None:
    schema = {
        "type": "object",
        "properties": {
            "status": {"type": "string", "enum": ["a", "b"], "description": "d"},
            "kind": {"type": ["string", "null"], "enum": ["x", "y", None]},
            "object": {"type": "string", "enum": ["thing"]},
            "format": {"type": "string", "format": "uri", "maxLength": 10, "pattern": "^a"},
        },
    }
    shaped = generate.reshape(schema)["properties"]
    assert shaped["status"] == {
        "description": "d",
        "anyOf": [{"type": "string", "enum": ["a", "b"]}, {"type": "string"}],
    }
    assert shaped["kind"]["anyOf"][-1] == {"type": "null"}
    assert shaped["object"] == {"type": "string", "enum": ["thing"]}
    assert shaped["format"] == {"type": "string"}


def test_loosen_overridden_untypes_a_base_member_its_extensions_redefine() -> None:
    schemas: dict[str, Any] = {
        "Envelope": {
            "type": "object",
            "required": ["id", "data"],
            "properties": {
                "id": {"type": "string"},
                "data": {"type": "object", "description": "d", "properties": {"object": {"type": "object"}}},
                "kept": {"type": "object", "properties": {"a": {"type": "string"}}},
            },
        },
        "PingEvent": {
            "allOf": [
                {"$ref": "#/components/schemas/Envelope"},
                {"type": "object", "properties": {"data": {"$ref": "#/components/schemas/PingData"}}},
            ]
        },
        "PingData": {"type": "object"},
    }
    loosened = generate.loosen_overridden(schemas)
    members = loosened["Envelope"]["properties"]
    assert members["data"] == {"description": "d"}
    assert members["id"] == {"type": "string"}
    assert members["kept"] == schemas["Envelope"]["properties"]["kept"]
    assert loosened["Envelope"]["required"] == ["id", "data"]
    assert loosened["PingEvent"] == schemas["PingEvent"]
    assert schemas["Envelope"]["properties"]["data"]["type"] == "object", "the input is not changed"


def test_event_models_follow_the_discriminator_of_the_event_schema() -> None:
    spec = {
        "components": {
            "schemas": {
                "Event": {
                    "discriminator": {
                        "propertyName": "type",
                        "mapping": {"a.b": "#/components/schemas/ABEvent", "c.d": "#/components/schemas/CDEvent"},
                    }
                }
            }
        }
    }
    assert generate.event_models(spec) == {"a.b": "ABEvent", "c.d": "CDEvent"}
    rendered = generate.render_events(spec)
    assert '"a.b": ABEvent,' in rendered
    assert "from .models import (" in rendered
    with pytest.raises(RuntimeError, match="discriminator"):
        generate.event_models({"components": {"schemas": {}}})


def test_package_has_no_forbidden_characters() -> None:
    forbidden = {chr(0x2020), chr(0x00AB), chr(0x00BB)}
    roots = [PACKAGE_ROOT / "src", PACKAGE_ROOT / "tests", PACKAGE_ROOT / "scripts"]
    files = [path for root in roots for path in root.rglob("*.py")] + [PACKAGE_ROOT / "README.md"]
    for path in files:
        for char in path.read_text(encoding="utf-8"):
            assert char not in forbidden, f"{path} contains U+{ord(char):04X}"
            assert unicodedata.category(char) != "So", f"{path} contains the symbol U+{ord(char):04X}"
