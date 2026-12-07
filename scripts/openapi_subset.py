"""Writes the part of an OpenAPI document this SDK is generated from: the operations of INCLUDED_TAGS and the
components they reach (filter_spec of scripts/generate.py).

    uv run python scripts/openapi_subset.py <in.json> <out.json>

CI compares the subsets of two versions of the document with oasdiff, so a breaking change only fails a build when
it touches what the SDK covers.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def subset_file(source: Path, target: Path) -> None:
    """Reads the document at `source` and writes its SDK subset to `target`."""
    spec = importlib.util.spec_from_file_location("opus_scripts_generate", SCRIPTS / "generate.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load scripts/generate.py")
    generate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generate)
    subset = generate.filter_spec(json.loads(source.read_text(encoding="utf-8")))
    target.write_text(json.dumps(subset, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: uv run python scripts/openapi_subset.py <in.json> <out.json>")
    subset_file(Path(sys.argv[1]), Path(sys.argv[2]))
