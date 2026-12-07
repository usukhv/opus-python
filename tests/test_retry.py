from __future__ import annotations

import httpx
import pytest

from opus import (
    ConflictError,
    InternalServerError,
    OpusConnectionError,
    OpusTimeoutError,
    RateLimitError,
    UnprocessableEntityError,
)
from opus._retry import backoff_delay
from opus.types import CreatedApiKey, Me, Workspace

from .helpers import FakeClock, client, json_response, mock_api, problem, sample

ME = json_response(sample(Me))
WORKSPACE = json_response(sample(Workspace), 201)


def test_retry_on_5xx_backs_off_exponentially_and_returns_the_success(clock: FakeClock) -> None:
    api = mock_api(problem(500, "internal_error"), problem(503, "unavailable"), ME)
    client(api).me.retrieve()
    assert len(api.calls) == 3
    assert len(clock.sleeps) == 2
    assert 0.375 <= clock.sleeps[0] <= 0.5
    assert 0.75 <= clock.sleeps[1] <= 1.0


def test_backoff_has_up_to_25_percent_jitter_and_a_cap() -> None:
    assert backoff_delay(0, lambda: 0.0) == 0.5
    assert backoff_delay(0, lambda: 1.0) == 0.375
    assert backoff_delay(2, lambda: 0.0) == 2.0
    assert backoff_delay(10, lambda: 0.0) == 8.0


def test_retry_gives_up_after_max_retries_with_the_last_error() -> None:
    api = mock_api(problem(500, "internal_error"), problem(500, "internal_error"), problem(503, "unavailable"))
    with pytest.raises(InternalServerError) as caught:
        client(api).me.retrieve()
    assert caught.value.code == "unavailable"
    assert len(api.calls) == 3


def test_max_retries_per_client_and_per_request() -> None:
    api = mock_api(problem(500, "internal_error"))
    with pytest.raises(InternalServerError):
        client(api, max_retries=0).me.retrieve()
    assert len(api.calls) == 1
    api = mock_api(problem(500, "internal_error"))
    with pytest.raises(InternalServerError):
        client(api, max_retries=0).me.retrieve(request_options={"max_retries": 4})
    assert len(api.calls) == 5


def test_retry_waits_retry_after_header_on_429(clock: FakeClock) -> None:
    api = mock_api(problem(429, "rate_limited", {"retryable": True}, {"retry-after": "7"}), ME)
    client(api).me.retrieve()
    assert clock.sleeps == [7]


def test_retry_prefers_retry_after_of_the_body(clock: FakeClock) -> None:
    api = mock_api(problem(429, "rate_limited", {"retry_after": 3}, {"retry-after": "9"}), ME)
    client(api).me.retrieve()
    assert clock.sleeps == [3]


def test_retry_does_not_wait_out_a_long_retry_after(clock: FakeClock) -> None:
    api = mock_api(problem(429, "daily_cap_exceeded", {"retry_after": 14_400}), ME)
    with pytest.raises(RateLimitError) as caught:
        client(api).me.retrieve()
    assert caught.value.retry_after == 14_400
    assert len(api.calls) == 1
    assert clock.sleeps == []


def test_retry_on_409_only_for_idempotency_in_progress() -> None:
    api = mock_api(problem(409, "idempotency_in_progress"), WORKSPACE)
    client(api).workspaces.create(external_id="a", name="b")
    assert len(api.calls) == 2
    api = mock_api(problem(409, "workspace_exists"), WORKSPACE)
    with pytest.raises(ConflictError):
        client(api).workspaces.create(external_id="a", name="b")
    assert len(api.calls) == 1


def test_other_4xx_is_not_retried() -> None:
    api = mock_api(problem(422, "invalid_input"), ME)
    with pytest.raises(UnprocessableEntityError):
        client(api).me.retrieve()
    assert len(api.calls) == 1


def test_retry_on_408_and_connection_errors() -> None:
    api = mock_api(problem(408, "request_timeout"), httpx.ConnectError("refused"), ME)
    client(api).me.retrieve()
    assert len(api.calls) == 3


def test_connection_that_keeps_failing_raises_connection_error() -> None:
    api = mock_api(httpx.ConnectError("refused"))
    with pytest.raises(OpusConnectionError, match="refused") as caught:
        client(api).me.retrieve()
    assert caught.value.status is None
    assert isinstance(caught.value.__cause__, httpx.ConnectError)
    assert len(api.calls) == 3


def test_each_attempt_times_out_then_timeout_error_is_raised() -> None:
    api = mock_api(httpx.ReadTimeout("slow"))
    with pytest.raises(OpusTimeoutError, match="timed out after 5 s") as caught:
        client(api, timeout=5).me.retrieve()
    assert isinstance(caught.value, OpusConnectionError)
    assert len(api.calls) == 3
    assert api.calls[0].extensions["timeout"]["read"] == 5


def test_timeout_per_request_overrides_the_client() -> None:
    api = mock_api(ME)
    client(api, timeout=5).me.retrieve(request_options={"timeout": 1.5})
    assert api.calls[0].extensions["timeout"] == {"connect": 1.5, "read": 1.5, "write": 1.5, "pool": 1.5}


def test_idempotency_key_is_one_per_call_and_reused_on_retries() -> None:
    api = mock_api(problem(500, "internal_error"), problem(500, "internal_error"), WORKSPACE)
    client(api).workspaces.create(external_id="a", name="b")
    keys = [call.headers["idempotency-key"] for call in api.calls]
    assert len(keys) == 3
    assert len(set(keys)) == 1
    assert len(keys[0]) >= 16


def test_idempotency_key_is_new_for_each_call() -> None:
    api = mock_api(WORKSPACE)
    opus_client = client(api)
    opus_client.workspaces.create(external_id="a", name="b")
    opus_client.workspaces.create(external_id="a", name="b")
    assert api.calls[0].headers["idempotency-key"] != api.calls[1].headers["idempotency-key"]


def test_idempotency_key_of_the_caller_is_used() -> None:
    api = mock_api(WORKSPACE)
    client(api).workspaces.create(external_id="a", name="b", request_options={"idempotency_key": "ws-customer-42"})
    assert api.calls[0].headers["idempotency-key"] == "ws-customer-42"


def test_reads_send_no_idempotency_key() -> None:
    api = mock_api(ME)
    client(api).me.retrieve()
    assert "idempotency-key" not in api.calls[0].headers


def test_write_the_api_does_not_deduplicate_is_repeated_only_after_429() -> None:
    created = json_response(sample(CreatedApiKey), 201)
    api = mock_api(problem(500, "internal_error"), created)
    with pytest.raises(InternalServerError):
        client(api).api_keys.create(scopes=["inbox:read"])
    assert len(api.calls) == 1
    assert "idempotency-key" not in api.calls[0].headers

    api = mock_api(httpx.ConnectError("reset"), created)
    with pytest.raises(OpusConnectionError):
        client(api).api_keys.create(scopes=["inbox:read"])
    assert len(api.calls) == 1

    api = mock_api(problem(429, "rate_limited", {"retry_after": 1}), created)
    client(api).api_keys.create(scopes=["inbox:read"])
    assert len(api.calls) == 2
