from __future__ import annotations

from typing import Any

import pytest

from opus import InternalServerError, OpusError
from opus.types import Account, ApiKey, UsageTotalList

from .helpers import REQUEST_ID, client, json_response, list_body, mock_api, problem, sample


def key(key_id: str) -> dict[str, Any]:
    return sample(ApiKey, id=key_id)


def three_pages() -> Any:
    return mock_api(
        json_response(list_body([key("k1"), key("k2")], "c2")),
        json_response(list_body([key("k3")], "c3")),
        json_response(list_body([key("k4")])),
    )


def test_iterating_a_list_yields_every_item_of_every_page() -> None:
    api = three_pages()
    ids = [item.id for item in client(api).api_keys.list()]
    assert ids == ["k1", "k2", "k3", "k4"]
    assert [call.url.params.get("cursor") for call in api.calls] == [None, "c2", "c3"]


def test_filters_are_kept_on_later_pages() -> None:
    api = three_pages()
    list(client(api).api_keys.list(limit=2, cursor="c1"))
    assert api.query(0) == {"limit": "2", "cursor": "c1"}
    assert api.query(1) == {"limit": "2", "cursor": "c2"}
    assert api.query(2) == {"limit": "2", "cursor": "c3"}
    api = mock_api(json_response(list_body([sample(Account)], "a2")), json_response(list_body([])))
    list(client(api).accounts.list(workspace_id="ws_1", status="active"))
    assert api.query(1) == {"workspace_id": "ws_1", "status": "active", "cursor": "a2"}


def test_iteration_stops_early_when_the_loop_breaks() -> None:
    api = three_pages()
    for item in client(api).api_keys.list():
        if item.id == "k2":
            break
    assert len(api.calls) == 1


def test_page_level_access_with_has_more_and_next_page() -> None:
    api = three_pages()
    page = client(api).api_keys.list()
    assert [item.id for item in page.data] == ["k1", "k2"]
    assert page.has_more is True
    assert page.next_cursor == "c2"
    assert page.has_next_page()
    page = page.next_page()
    page = page.next_page()
    assert [item.id for item in page.data] == ["k4"]
    assert page.has_more is False
    assert page.next_cursor is None
    assert not page.has_next_page()
    with pytest.raises(OpusError, match="last page"):
        page.next_page()


def test_iter_pages_walks_the_pages() -> None:
    api = three_pages()
    sizes = [len(page.data) for page in client(api).api_keys.list().iter_pages()]
    assert sizes == [2, 1, 1]


def test_each_page_carries_its_response() -> None:
    api = three_pages()
    page = client(api).api_keys.list()
    assert page.api_response.request_id == REQUEST_ID
    assert page.api_response.status_code == 200
    assert page.data[0].api_response is None


def test_members_of_a_particular_list_stay_in_body() -> None:
    body = sample(UsageTotalList, group_by="kind")
    api = mock_api(json_response({**list_body([]), "group_by": "kind"}), json_response(body))
    opus_client = client(api)
    assert opus_client.request_list("/usage").body["group_by"] == "kind"
    assert opus_client.usage.retrieve(group_by="kind").group_by == "kind"


def test_empty_next_cursor_of_an_older_list_is_the_last_page() -> None:
    api = mock_api(json_response({"object": "list", "data": [key("k1")], "has_more": False, "next_cursor": ""}))
    page = client(api).api_keys.list()
    assert page.next_cursor is None
    assert [item.id for item in page] == ["k1"]
    assert len(api.calls) == 1


def test_iteration_raises_when_a_later_page_fails() -> None:
    api = mock_api(json_response(list_body([key("k1")], "c2")), problem(500, "internal_error"))
    seen = []
    with pytest.raises(InternalServerError):
        for item in client(api, max_retries=0).api_keys.list():
            seen.append(item.id)
    assert seen == ["k1"]
