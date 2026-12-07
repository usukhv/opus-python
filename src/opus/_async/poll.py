"""Polling a resource until it reaches a final state."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from .. import _time
from ..errors import OpusError, OpusWaitTimeoutError

DEFAULT_WAIT_TIMEOUT = 60.0
"""Default total seconds a `wait_for` or `send_and_wait` helper waits."""
DEFAULT_POLL_INTERVAL = 1.0
"""Default seconds before the first poll; each later delay is half as long again, up to MAX_POLL_INTERVAL."""
MAX_POLL_INTERVAL = 5.0

T = TypeVar("T")


def _non_negative(name: str, value: float | None, fallback: float) -> float:
    if value is None:
        return fallback
    if not 0 <= value < float("inf"):
        raise OpusError(f"{name} must be a number of 0 or more.")
    return value


async def poll_until(
    load: Callable[[], Coroutine[Any, Any, T]],
    done: Callable[[T], bool],
    describe: Callable[[T], str],
    *,
    initial: T | None = None,
    timeout: float | None = None,
    poll_interval: float | None = None,
    until: Callable[[T], bool] | None = None,
) -> T:
    """Loads a resource until `until` (or the default `done`) accepts it.

    The resource is always checked once more when the time runs out, then an `OpusWaitTimeoutError` carries it
    as last seen.
    """
    total = _non_negative("timeout", timeout, DEFAULT_WAIT_TIMEOUT)
    interval = max(0.001, _non_negative("poll_interval", poll_interval, DEFAULT_POLL_INTERVAL))
    accept = until or done
    deadline = _time.monotonic() + total

    current = initial if initial is not None else await load()
    while True:
        if accept(current):
            return current
        left = deadline - _time.monotonic()
        if left <= 0:
            raise OpusWaitTimeoutError(
                f"Gave up after {total:g} s: {describe(current)} has not reached a final state yet.",
                resource=current,
            )
        await _time.async_sleep(min(interval, left))
        current = await load()
        interval = min(interval * 1.5, MAX_POLL_INTERVAL)
