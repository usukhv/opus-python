from __future__ import annotations

import re
from pathlib import Path

import httpx
import pytest

import opus
from opus import API_VERSION, SDK_VERSION, Opus, OpusError, OpusModel
from opus.types import ApiKey, Me, Workspace

from .helpers import REQUEST_ID, client, json_response, list_body, mock_api, sample


def test_client_sends_key_version_and_client_name() -> None:
    api = mock_api(json_response(sample(Me)))
    me = client(api).me.retrieve()
    request = api.calls[0]
    assert str(request.url) == "https://api.opus.mn/v1/me"
    assert request.method == "GET"
    assert request.headers["authorization"] == "Bearer opus_test_key"
    assert request.headers["opus-version"] == API_VERSION
    assert request.headers["opus-client"] == f"opus-sdk-python/{SDK_VERSION}"
    assert request.headers["accept"] == "application/json"
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert isinstance(me, Me)


def test_sdk_version_matches_pyproject_and_api_version_is_a_date() -> None:
    pyproject = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"$', pyproject, flags=re.MULTILINE)
    assert match is not None
    assert match.group(1) == SDK_VERSION
    assert opus.__version__ == SDK_VERSION
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", API_VERSION)


def test_client_reads_key_and_base_url_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPUS_API_KEY", "opus_env_key")
    monkeypatch.setenv("OPUS_BASE_URL", "https://api.example.test/v1/")
    api = mock_api(json_response(sample(Me)))
    env_client = Opus(http_client=httpx.Client(transport=httpx.MockTransport(api)))
    env_client.me.retrieve()
    assert str(api.calls[0].url) == "https://api.example.test/v1/me"
    assert api.calls[0].headers["authorization"] == "Bearer opus_env_key"


def test_client_without_key_refuses_to_start() -> None:
    with pytest.raises(OpusError, match="No API key"):
        Opus()


def test_client_selects_production_environment_and_base_url_wins() -> None:
    assert Opus("k").base_url == "https://api.opus.mn/v1"
    assert Opus("k", environment="production").base_url == "https://api.opus.mn/v1"
    assert (
        Opus("k", environment="production", base_url="http://localhost:8080/v1").base_url == "http://localhost:8080/v1"
    )
    with pytest.raises(OpusError, match="Unknown environment"):
        Opus("k", environment="next")  # type: ignore[arg-type]


def test_client_rejects_negative_timeout_and_retries() -> None:
    with pytest.raises(OpusError, match="timeout"):
        Opus("k", timeout=-1)
    with pytest.raises(OpusError, match="max_retries"):
        Opus("k", max_retries=-1)


def test_client_sends_overridden_version_and_default_headers() -> None:
    api = mock_api(json_response(sample(Me)))
    custom = client(api, version="2026-01-01", default_headers={"X-Tenant": "blue"})
    custom.me.retrieve(request_options={"headers": {"X-Trace": "t1"}})
    headers = api.calls[0].headers
    assert headers["opus-version"] == "2026-01-01"
    assert headers["x-tenant"] == "blue"
    assert headers["x-trace"] == "t1"


def test_query_parameters_are_serialised_and_empty_ones_skipped() -> None:
    api = mock_api(json_response(list_body([])))
    client(api).request_list("/things", query={"limit": 10, "flag": True, "none": None, "tags": ["a", "b"], "q": "x y"})
    url = api.calls[0].url
    assert url.params.get_list("tags") == ["a", "b"]
    assert url.params["limit"] == "10"
    assert url.params["flag"] == "true"
    assert url.params["q"] == "x y"
    assert "none" not in url.params


def test_path_parameters_are_encoded_and_empty_ones_rejected() -> None:
    api = mock_api(json_response(sample(Workspace)))
    opus_client = client(api)
    opus_client.workspaces.retrieve("ws/1 2")
    assert api.path() == "/v1/workspaces/ws%2F1%202"
    with pytest.raises(ValueError, match="non-empty id"):
        opus_client.workspaces.retrieve("")
    assert len(api.calls) == 1


def test_write_sends_json_body_with_content_type() -> None:
    api = mock_api(json_response(sample(Workspace), 201))
    workspace = client(api).workspaces.create(external_id="customer-42", name="Цэнхэр тэнгэр")
    request = api.calls[0]
    assert request.method == "POST"
    assert request.headers["content-type"] == "application/json"
    assert api.body() == {"external_id": "customer-42", "name": "Цэнхэр тэнгэр"}
    assert "Цэнхэр".encode() in request.content
    assert isinstance(workspace, Workspace)


def test_result_exposes_response_request_id_rate_limit_and_replay_flag() -> None:
    headers = {
        "x-ratelimit-limit": "600",
        "x-ratelimit-remaining": "599",
        "x-ratelimit-reset": "42",
        "idempotent-replayed": "true",
    }
    api = mock_api(json_response(sample(Workspace), 201, headers))
    workspace = client(api).workspaces.create(external_id="a", name="b")
    response = workspace.api_response
    assert response is not None
    assert response.request_id == REQUEST_ID
    assert response.api_version == "2026-12-01"
    assert response.rate_limit is not None
    assert (response.rate_limit.limit, response.rate_limit.remaining, response.rate_limit.reset) == (600, 599, 42)
    assert response.idempotent_replayed is True
    assert response.status_code == 201
    assert response.headers["x-request-id"] == REQUEST_ID
    assert "api_response" not in workspace.to_dict()


def test_models_keep_unknown_members_and_open_enum_values() -> None:
    body = sample(ApiKey, status="brand_new_status", added_later={"a": 1})
    api = mock_api(json_response(body))
    key = client(api).api_keys.revoke("key_1")
    assert key.status == "brand_new_status"
    assert key.to_dict()["added_later"] == {"a": 1}


def test_body_that_does_not_match_the_model_raises_opus_error() -> None:
    api = mock_api(json_response({"unexpected": True}))
    with pytest.raises(OpusError, match="does not understand") as caught:
        client(api).workspaces.retrieve("ws_1")
    assert caught.value.request_id == REQUEST_ID
    assert caught.value.status == 200


def test_body_that_is_not_json_raises_opus_error() -> None:
    api = mock_api(httpx.Response(200, content=b"<html>"))
    with pytest.raises(OpusError, match="not JSON"):
        client(api).me.retrieve()


def test_request_calls_uncovered_operations_with_the_same_machinery() -> None:
    api = mock_api(
        json_response({"ok": True}),
        json_response({"id": "x", "extra": 1}),
        json_response(list_body([{"id": "a"}], "c2")),
        json_response(list_body([{"id": "b"}])),
    )
    opus_client = client(api)
    raw = opus_client.request("POST", "/some/new-operation", body={"name": "value"}, query={"dry_run": True})
    assert raw == {"ok": True}
    assert api.calls[0].headers["idempotency-key"]
    assert api.calls[0].url.params["dry_run"] == "true"
    model = opus_client.request("GET", "/some/thing", cast_to=OpusModel)
    assert model.to_dict() == {"id": "x", "extra": 1}
    assert "idempotency-key" not in api.calls[1].headers
    items = [item.to_dict()["id"] for item in opus_client.request_list("/some/new-list", query={"limit": 1})]
    assert items == ["a", "b"]
    assert api.query(3) == {"limit": "1", "cursor": "c2"}


def test_context_manager_closes_only_an_owned_http_client() -> None:
    api = mock_api(json_response(sample(Me)))
    http_client = httpx.Client(transport=httpx.MockTransport(api))
    with Opus("k", http_client=http_client) as opus_client:
        opus_client.me.retrieve()
    assert not http_client.is_closed
    with Opus("k") as owned:
        inner = owned._http
    assert inner.is_closed
