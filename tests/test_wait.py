from __future__ import annotations

from typing import Any

import httpx
import pytest

from opus import NotFoundError, OpusError, OpusWaitTimeoutError
from opus.types import LastError, Message, Post, PostGroup, SmsMessage

from .helpers import FakeClock, client, json_response, mock_api, problem, sample


def message(status: str, **extra: Any) -> httpx.Response:
    return json_response(sample(Message, id="msg_1", status=status, **extra), 202 if status == "queued" else 200)


def sms(status: str) -> httpx.Response:
    return json_response(sample(SmsMessage, id="sms_1", status=status), 202 if status == "queued" else 200)


def post(status: str) -> httpx.Response:
    return json_response(sample(Post, id="post_1", status=status))


def test_send_returns_the_queued_message_of_the_202_without_wait() -> None:
    api = mock_api(message("queued"))
    sent = client(api).messages.send("conv_1", text="Hello")
    assert sent.status == "queued"
    assert sent.api_response is not None
    assert sent.api_response.status_code == 202
    assert api.path() == "/v1/conversations/conv_1/messages"
    assert api.query() == {}
    assert api.body() == {"text": "Hello"}
    assert api.calls[0].headers["idempotency-key"]


def test_send_puts_wait_in_the_query_not_in_the_body() -> None:
    api = mock_api(message("sent"))
    client(api).messages.send("conv_1", text="Hello", wait=10, human_agent=True)
    assert api.query() == {"wait": "10"}
    assert api.body() == {"text": "Hello", "human_agent": True}


def test_wait_for_polls_with_a_growing_interval_until_a_final_status(clock: FakeClock) -> None:
    api = mock_api(message("queued"), message("queued"), message("sending"), message("sent"))
    done = client(api).messages.wait_for("msg_1")
    assert done.status == "sent"
    assert [api.path(i) for i in range(4)] == ["/v1/messages/msg_1"] * 4
    assert clock.sleeps == [1.0, 1.5, 2.25]


def test_wait_for_poll_interval_is_capped(clock: FakeClock) -> None:
    api = mock_api(*[message("queued")] * 6, message("sent"))
    client(api).messages.wait_for("msg_1", poll_interval=2)
    assert clock.sleeps == [2, 3, 4.5, 5, 5, 5]


def test_wait_for_returns_a_failed_message_instead_of_raising() -> None:
    last_error = sample(LastError, code="outside_window")
    api = mock_api(message("queued"), message("failed", last_error=last_error))
    failed = client(api).messages.wait_for("msg_1")
    assert failed.status == "failed"
    assert failed.last_error is not None
    assert failed.last_error.code == "outside_window"


def test_wait_for_keeps_polling_on_an_unknown_status_and_times_out(clock: FakeClock) -> None:
    api = mock_api(message("teleporting"))
    with pytest.raises(OpusWaitTimeoutError, match="Gave up after 10 s: message msg_1") as caught:
        client(api).messages.wait_for("msg_1", timeout=10)
    assert isinstance(caught.value, OpusError)
    assert caught.value.resource.status == "teleporting"
    assert sum(clock.sleeps) == pytest.approx(10)
    assert len(api.calls) == len(clock.sleeps) + 1


def test_wait_for_honours_a_custom_until() -> None:
    api = mock_api(message("sent"), message("delivered"), message("read"))
    done = client(api).messages.wait_for("msg_1", until=lambda m: m.status == "read")
    assert done.status == "read"
    assert len(api.calls) == 3


def test_wait_for_skips_the_first_request_with_initial() -> None:
    api = mock_api(message("sent"))
    opus_client = client(api)
    known = opus_client.messages.retrieve("msg_1")
    assert opus_client.messages.wait_for("msg_1", initial=known) is known
    assert len(api.calls) == 1


def test_wait_for_raises_the_api_error_of_a_poll() -> None:
    api = mock_api(message("queued"), problem(404, "not_found"))
    with pytest.raises(NotFoundError):
        client(api).messages.wait_for("msg_1")


def test_wait_for_rejects_a_negative_timeout() -> None:
    api = mock_api(message("queued"))
    with pytest.raises(OpusError, match="timeout must be"):
        client(api).messages.wait_for("msg_1", timeout=-1)
    with pytest.raises(OpusError, match="poll_interval must be"):
        client(api).messages.wait_for("msg_1", poll_interval=-1)
    assert len(api.calls) == 0


def test_send_and_wait_asks_the_server_to_wait_and_returns_a_final_answer_at_once(clock: FakeClock) -> None:
    api = mock_api(message("sent"))
    done = client(api).messages.send_and_wait("conv_1", text="Hello")
    assert done.status == "sent"
    assert len(api.calls) == 1
    assert api.query() == {"wait": "30"}
    assert clock.sleeps == []


def test_send_and_wait_polls_after_a_queued_202_and_sends_once() -> None:
    api = mock_api(message("queued"), message("queued"), message("delivered"))
    done = client(api).messages.send_and_wait("conv_1", text="Hello")
    assert done.status == "delivered"
    assert [call.method for call in api.calls] == ["POST", "GET", "GET"]


def test_send_and_wait_keeps_the_server_wait_inside_both_timeouts_and_an_explicit_wait() -> None:
    api = mock_api(message("sent"))
    opus_client = client(api)
    opus_client.messages.send_and_wait("conv_1", text="a", timeout=12.7)
    assert api.query() == {"wait": "12"}
    opus_client.messages.send_and_wait("conv_1", text="a", request_options={"timeout": 20})
    assert api.query() == {"wait": "10"}
    client(api, timeout=8).messages.send_and_wait("conv_1", text="a")
    assert api.query() == {"wait": "4"}
    opus_client.messages.send_and_wait("conv_1", text="a", wait=3)
    assert api.query() == {"wait": "3"}
    opus_client.messages.send_and_wait("conv_1", text="a", timeout=0)
    assert api.query() == {"wait": "0"}


def test_send_and_wait_times_out_with_the_message_as_last_seen(clock: FakeClock) -> None:
    def held(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            clock.now += 5  # the server held the request for its wait
        return message("queued")

    api = mock_api(held)
    with pytest.raises(OpusWaitTimeoutError) as caught:
        client(api).messages.send_and_wait("conv_1", text="Hello", timeout=6)
    assert caught.value.resource.id == "msg_1"
    assert api.query(0) == {"wait": "6"}
    assert sum(clock.sleeps) == pytest.approx(1)


def test_sms_send_returns_the_queued_message_of_the_202() -> None:
    api = mock_api(sms("queued"))
    queued = client(api).sms.messages.send(to="+97699112233", text="Your code is 4821", category="otp")
    assert queued.status == "queued"
    assert api.path() == "/v1/sms/messages"
    assert api.body() == {"to": "+97699112233", "text": "Your code is 4821", "category": "otp"}


def test_sms_send_and_wait_sends_once_and_polls_until_handed_to_the_operator() -> None:
    api = mock_api(sms("queued"), sms("sending"), sms("sent"))
    done = client(api).sms.messages.send_and_wait(to="+97699112233", text="Hi", category="transactional")
    assert done.status == "sent"
    assert [call.method for call in api.calls] == ["POST", "GET", "GET"]
    assert api.path(1) == "/v1/sms/messages/sms_1"


def test_sms_wait_for_delivery_report_with_until_and_timeout_on_queued() -> None:
    api = mock_api(sms("sent"), sms("delivered"))
    done = client(api).sms.messages.wait_for("sms_1", until=lambda m: m.status in ("delivered", "failed"))
    assert done.status == "delivered"
    api = mock_api(sms("queued"))
    with pytest.raises(OpusWaitTimeoutError, match="SMS sms_1"):
        client(api).sms.messages.wait_for("sms_1", timeout=3)


def test_post_wait_for_polls_through_scheduled_and_publishing_to_published() -> None:
    group = json_response(sample(PostGroup, posts=[sample(Post, id="post_1", status="scheduled")]), 202)
    api = mock_api(group, post("publishing"), post("published"))
    opus_client = client(api)
    created = opus_client.posts.create(account_ids=["acct_1"], text="We open at 9 tomorrow.")
    done = opus_client.posts.wait_for(created.posts[0].id, initial=created.posts[0])
    assert done.status == "published"
    assert [api.path(i) for i in range(3)] == ["/v1/posts", "/v1/posts/post_1", "/v1/posts/post_1"]


def test_post_wait_for_returns_a_failed_post_instead_of_raising() -> None:
    api = mock_api(post("failed"))
    assert client(api).posts.wait_for("post_1").status == "failed"
