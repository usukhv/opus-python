from __future__ import annotations

import pytest

from .helpers import FakeClock, install_clock


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("OPUS_API_KEY", "OPUS_BASE_URL", "OPUS_WEBHOOK_SECRET"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    """No test really sleeps: the backoff and the polls run on a fake clock."""
    return install_clock(monkeypatch)
