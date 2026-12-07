"""What the starter does with an event: answer every incoming message."""

from __future__ import annotations

from opus import Event, Opus
from opus.types import MessageReceivedEvent

REPLY = "Thanks for your message. We will get back to you shortly."
"""The answer to every message. Fixed on purpose: the customer's text is data, never echoed into a reply or a prompt."""


def answer(opus: Opus, event: Event) -> None:
    """Answers a `message.received` event in its conversation; other events are ignored.

    The idempotency key is derived from the event id, so a delivery that Opus retries (deliveries are at least
    once) sends the reply only once.
    """
    if not isinstance(event, MessageReceivedEvent):
        return
    conversation = event.data.conversation
    print(f"message {event.data.object.id} in {conversation.id} on {conversation.channel or 'unknown channel'}")
    reply = opus.messages.create(
        conversation=conversation.id,
        text=REPLY,
        request_options={"idempotency_key": f"reply-{event.id}"},
    )
    print(f"replied with {reply.id} ({reply.status})")
