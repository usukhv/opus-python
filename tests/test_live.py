"""A read-only smoke test against a running API. Runs only when both variables are set:

OPUS_SDK_LIVE_KEY=opus_live_... OPUS_SDK_LIVE_BASE_URL=https://api.opus.mn/v1 uv run pytest tests/test_live.py
"""

from __future__ import annotations

import os

import pytest

from opus import AsyncOpus, Opus

LIVE_KEY = os.environ.get("OPUS_SDK_LIVE_KEY")
LIVE_BASE_URL = os.environ.get("OPUS_SDK_LIVE_BASE_URL")

pytestmark = pytest.mark.skipif(not (LIVE_KEY and LIVE_BASE_URL), reason="OPUS_SDK_LIVE_KEY and _BASE_URL not set")


def test_live_reads_me_and_first_pages() -> None:
    with Opus(LIVE_KEY, base_url=LIVE_BASE_URL) as opus:
        me = opus.me.retrieve()
        assert me.organization.id
        assert me.api_response is not None
        assert me.api_response.request_id
        assert opus.workspaces.list(limit=1).api_response.status_code == 200
        assert opus.api_keys.list(limit=1).api_response.status_code == 200


async def test_live_async_reads_me() -> None:
    async with AsyncOpus(LIVE_KEY, base_url=LIVE_BASE_URL) as opus:
        me = await opus.me.retrieve()
        assert me.key.scopes is not None
