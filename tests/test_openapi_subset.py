"""scripts/openapi_subset.py writes the part of the OpenAPI document the SDK is generated from."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

PACKAGE_ROOT = Path(__file__).resolve().parent.parent


def _load_script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"opus_scripts_{name}", PACKAGE_ROOT / "scripts" / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


openapi_subset = _load_script("openapi_subset")

DOC = {
    "openapi": "3.1.0",
    "info": {"title": "Opus API", "version": "1"},
    "paths": {
        "/me": {"get": {"tags": ["system"], "responses": {"200": {"$ref": "#/components/responses/Me"}}}},
        "/internal": {"get": {"tags": ["not_in_the_sdk"], "responses": {}}},
    },
    "components": {
        "responses": {"Me": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Me"}}}}},
        "schemas": {"Me": {"type": "object"}, "Unused": {"type": "object"}},
    },
}


def test_subset_keeps_the_sdk_tags_and_the_components_they_reach(tmp_path: Path) -> None:
    source = tmp_path / "in.json"
    target = tmp_path / "out.json"
    source.write_text(json.dumps(DOC), encoding="utf-8")
    openapi_subset.subset_file(source, target)
    subset = json.loads(target.read_text(encoding="utf-8"))
    assert list(subset["paths"]) == ["/me"]
    assert list(subset["components"]["schemas"]) == ["Me"]
    assert list(subset["components"]["responses"]) == ["Me"]
