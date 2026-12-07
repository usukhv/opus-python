from __future__ import annotations

from email.utils import formatdate

import httpx
import pytest

from opus import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    InternalServerError,
    NotFoundError,
    OpusAPIError,
    OpusError,
    PaymentRequiredError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
)
from opus.errors import parse_retry_after

from .helpers import REQUEST_ID, client, mock_api, problem


def test_error_lifts_every_member_of_problem_details() -> None:
    extra = {
        "error_type": "invalid_request",
        "retryable": False,
        "field": "text",
        "hint": "Send a template instead.",
        "details": {"allowed": ["template"]},
        "platform": {"code": 10},
    }
    api = mock_api(problem(422, "outside_window", extra))
    with pytest.raises(UnprocessableEntityError) as caught:
        client(api).me.retrieve()
    error = caught.value
    assert isinstance(error, OpusAPIError)
    assert isinstance(error, OpusError)
    assert error.status == 422
    assert error.code == "outside_window"
    assert error.error_type == "invalid_request"
    assert error.request_id == REQUEST_ID
    assert error.retryable is False
    assert error.retry_after is None
    assert error.hint == "Send a template instead."
    assert error.details == {"allowed": ["template"]}
    assert error.doc_url == "https://docs.opus.mn/errors/outside_window"
    assert error.field == "text"
    assert error.headers is not None
    assert error.headers["x-request-id"] == REQUEST_ID
    assert error.problem is not None
    assert error.problem["platform"] == {"code": 10}
    assert str(error) == "422 outside_window: detail of outside_window"


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, BadRequestError),
        (401, AuthenticationError),
        (402, PaymentRequiredError),
        (403, PermissionDeniedError),
        (404, NotFoundError),
        (409, ConflictError),
        (422, UnprocessableEntityError),
        (429, RateLimitError),
        (500, InternalServerError),
        (503, InternalServerError),
        (418, OpusAPIError),
    ],
)
def test_error_class_follows_the_status(status: int, expected: type[OpusAPIError]) -> None:
    api = mock_api(problem(status, "some_code"))
    with pytest.raises(OpusAPIError) as caught:
        client(api, max_retries=0).me.retrieve()
    assert type(caught.value) is expected


def test_error_describes_a_response_that_is_not_problem_details() -> None:
    api = mock_api(httpx.Response(502, headers={"x-request-id": "req_gw", "retry-after": "3"}, content=b"<html>"))
    with pytest.raises(InternalServerError) as caught:
        client(api, max_retries=0).me.retrieve()
    error = caught.value
    assert error.code is None
    assert error.doc_url is None
    assert error.problem is None
    assert error.request_id == "req_gw"
    assert error.retryable is True
    assert error.retry_after == 3
    assert str(error) == "502 Bad Gateway"


def test_error_reads_insufficient_scope_details() -> None:
    extra = {"error_type": "permission", "details": {"required_scope": "keys:write", "granted_scopes": ["inbox:read"]}}
    api = mock_api(problem(403, "insufficient_scope", extra))
    with pytest.raises(PermissionDeniedError) as caught:
        client(api).api_keys.create(scopes=["keys:write"])
    assert caught.value.code == "insufficient_scope"
    assert caught.value.details is not None
    assert caught.value.details["required_scope"] == "keys:write"


def test_parse_retry_after_reads_seconds_or_an_http_date() -> None:
    now = 1_800_000_000.0
    assert parse_retry_after("7") == 7
    assert parse_retry_after(" 12 ") == 12
    assert parse_retry_after(formatdate(now + 30, usegmt=True), now) == 30
    assert parse_retry_after(formatdate(now - 30, usegmt=True), now) == 0
    assert parse_retry_after("soon") is None
    assert parse_retry_after("") is None
    assert parse_retry_after(None) is None
