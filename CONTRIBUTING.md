# Contributing

Thank you for helping with the Opus Python SDK.

## How this repository works

The SDK is developed next to the Opus API in Opus's main repository, so that a change to the API and the SDK change
it needs are tested together. This repository receives a copy of the SDK, its starters and the bundled OpenAPI
document from there; each sync is one commit. Versions and release notes (`CHANGELOG.md`) are written there too
and arrive with the sync; releases are built and published here, by GitHub Actions.

- **Issues** are welcome here: bugs, missing operations, documentation, ideas.
- **Pull requests** are welcome too. A maintainer reviews it here, applies the change in the main repository with
  you as co-author (`Co-authored-by`), and the next sync brings it back; your pull request is then closed with a
  link to the sync commit.
- `src/opus/_generated/` and `src/opus/_sync/` are generated: change the generators (`scripts/`) or the
  hand-written code in `src/opus/_async/` instead.

## Develop

With [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest && uv build
uv run python scripts/generate.py        # src/opus/_generated/ from openapi/openapi.json
uv run python scripts/generate_tools.py  # src/opus/_generated/tools.py from openapi/tools.json
uv run python scripts/unasync.py         # src/opus/_sync/ from src/opus/_async/
```

The tests fail when a generated file differs from what the generators produce. The starters in `examples/` use the
SDK of this repository (an editable path dependency): `cd examples/fastapi && uv sync && uv run pytest`.

## Releases

A maintainer bumps the version and dates the notes in the main repository; after the sync is merged here, pushing
the tag `v<version>` starts `.github/workflows/release.yml`, which tests, builds and publishes to PyPI with trusted
publishing and attestations, and creates the GitHub release from `CHANGELOG.md`.

## Security

Do not open an issue for a vulnerability; see [SECURITY.md](SECURITY.md).
