"""When a failed attempt is repeated, and after how long. Shared by the sync and async transports."""

from __future__ import annotations

import random
from collections.abc import Callable

from .errors import OpusAPIError, OpusConnectionError, OpusError

INITIAL_BACKOFF = 0.5
"""First backoff delay in seconds; it doubles on every attempt up to MAX_BACKOFF."""
MAX_BACKOFF = 8.0
MAX_ADVISED_WAIT = 60.0
"""The longest wait in seconds the SDK accepts from Retry-After or `retry_after`.

A longer one (a daily cap resets at UTC midnight) is not waited out: the error is raised at once with its
`retry_after`.
"""


def is_retryable(error: OpusError, safe: bool) -> bool:
    """Whether a failed attempt may be repeated.

    `safe` means repeating cannot run the operation twice: a GET, or a write sent with an Idempotency-Key the
    operation honours. An unsafe write is repeated only when the API certainly did not run it (429).
    """
    if isinstance(error, OpusConnectionError):
        return safe
    if not isinstance(error, OpusAPIError):
        return False
    status = error.status
    if status == 429:
        return True
    if status == 409:
        return error.code == "idempotency_in_progress"
    if status == 408 or status >= 500:
        return safe
    return False


def backoff_delay(retries_so_far: int, rand: Callable[[], float] = random.random) -> float:
    """Exponential backoff with up to 25% jitter below the nominal delay: 0.5 s, 1 s, 2 s, ... capped at 8 s."""
    nominal = min(INITIAL_BACKOFF * 2**retries_so_far, MAX_BACKOFF)
    return float(nominal * (1 - 0.25 * rand()))


def retry_delay(error: OpusError, retries_so_far: int, max_retries: int, safe: bool) -> float | None:
    """Seconds to wait before the next attempt, or None to give up and raise.

    The API's own advice (`retry_after` in the body or the Retry-After header, already merged into
    `error.retry_after`) wins over the backoff.
    """
    if retries_so_far >= max_retries or not is_retryable(error, safe):
        return None
    if error.retry_after is not None and error.retry_after >= 0:
        return None if error.retry_after > MAX_ADVISED_WAIT else error.retry_after
    return backoff_delay(retries_so_far)
