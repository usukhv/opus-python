"""The async client on the paths where it differs from the sync one: awaiting, async iteration, sleeping."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from opus import AsyncOpus, InternalServerError, OpusConnectionError, OpusError, OpusWaitTimeoutError
from opus.types import ApiKey, Me, Message, Workspace

from .helpers import FakeClock, async_client, json_response, list_body, mock_api, problem, sample


async def test_async_client_sends_the_same_headers() -> None:
    api = mock_api(json_response(sample(Me)))
    me = await async_client(api).me.retrieve()
    assert isinstance(me, Me)
    assert api.calls[0].headers["authorization"] == "Bearer opus_test_key"
    assert api.calls[0].headers["opus-client"].startswith("opus-sdk-python/")


async def test_async_retry_backs_off_and_reuses_the_idempotency_key(clock: FakeClock) -> None:
    created = json_response(sample(Workspace), 201)
    api = mock_api(problem(500, "internal_error"), httpx.ConnectError("reset"), created)
    workspace = await async_client(api).workspaces.create(external_id="a", name="b")
    assert isinstance(workspace, Workspace)
    assert len({call.headers["idempotency-key"] for call in api.calls}) == 1
    assert len(clock.sleeps) == 2


async def test_async_errors_are_typed() -> None:
    api = mock_api(problem(503, "unavailable"))
    with pytest.raises(InternalServerError) as caught:
        await async_client(api, max_retries=0).me.retrieve()
    assert caught.value.code == "unavailable"
    api = mock_api(httpx.ConnectError("refused"))
    with pytest.raises(OpusConnectionError):
        await async_client(api, max_retries=1).me.retrieve()
    assert len(api.calls) == 2


async def test_async_iteration_yields_every_item_of_every_page() -> None:
    api = mock_api(
        json_response(list_body([sample(ApiKey, id="k1"), sample(ApiKey, id="k2")], "c2")),
        json_response(list_body([sample(ApiKey, id="k3")])),
    )
    opus_client = async_client(api)
    page = await opus_client.api_keys.list(limit=2)
    assert [item.id for item in page.data] == ["k1", "k2"]
    assert [item.id async for item in page] == ["k1", "k2", "k3"]
    assert api.query(1) == {"limit": "2", "cursor": "c2"}
    sizes = [len(p.data) async for p in (await opus_client.api_keys.list()).iter_pages()]
    assert sizes == [1]
    with pytest.raises(OpusError, match="last page"):
        await (await opus_client.api_keys.list()).next_page()


async def test_async_wait_for_polls_and_times_out(clock: FakeClock) -> None:
    def message(status: str) -> httpx.Response:
        return json_response(sample(Message, id="msg_1", status=status))

    api = mock_api(message("queued"), message("sent"))
    done = await async_client(api).messages.wait_for("msg_1")
    assert done.status == "sent"
    assert clock.sleeps == [1.0]

    api = mock_api(message("queued"))
    with pytest.raises(OpusWaitTimeoutError) as caught:
        await async_client(api).messages.wait_for("msg_1", timeout=4)
    assert caught.value.resource.status == "queued"


async def test_async_send_and_wait_sends_once_then_polls() -> None:
    def message(status: str) -> httpx.Response:
        return json_response(sample(Message, id="msg_1", status=status), 202)

    api = mock_api(message("queued"), message("delivered"))
    done = await async_client(api).messages.send_and_wait("conv_1", text="Hello", timeout=20)
    assert done.status == "delivered"
    assert [call.method for call in api.calls] == ["POST", "GET"]
    assert api.query(0) == {"wait": "20"}


async def test_async_calls_run_concurrently_on_one_client() -> None:
    api = mock_api(json_response(sample(Me)))
    opus_client = async_client(api)
    results = await asyncio.gather(*[opus_client.me.retrieve() for _ in range(5)])
    assert len(results) == 5
    assert len(api.calls) == 5


async def test_async_context_manager_closes_only_an_owned_http_client() -> None:
    api = mock_api(json_response(sample(Me)))
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(api))
    async with AsyncOpus("k", http_client=http_client) as opus_client:
        await opus_client.me.retrieve()
    assert not http_client.is_closed
    async with AsyncOpus("k") as owned:
        inner = owned._http
    assert inner.is_closed
