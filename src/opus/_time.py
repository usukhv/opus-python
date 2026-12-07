"""The clock and the sleeps of the SDK, in one place so tests can replace them."""

from __future__ import annotations

import asyncio
import time


def monotonic() -> float:
    return time.monotonic()


def sleep(seconds: float) -> None:
    time.sleep(seconds)


async def async_sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)
