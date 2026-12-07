"""What the starter does with an event: read the context, ask the model, reply or hand the conversation to a person."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from opus import Event, Opus, OpusAPIError, RequestOptions
from opus.types import MessageReceivedEvent

from .model import DEFAULT_INSTRUCTIONS, Handoff, Ignore, ModelFn, build_input

FINAL_CODES = {"conversation_handed_off", "agents_paused", "conversation_cap_exceeded", "outside_window"}
"""Codes that end the delivery without a retry: the API refused on purpose (a person took the conversation, the
organization paused its agents, the per-conversation cap is reached), and a retry would be refused the same way."""


@dataclass(frozen=True)
class Outcome:
    action: Literal["replied", "suggested", "handed_off", "skipped"]
    detail: str


def handle_event(
    opus: Opus,
    event: Event,
    model: ModelFn,
    *,
    mode: Literal["send", "suggest"] = "send",
    instructions: str = DEFAULT_INSTRUCTIONS,
    messages: int = 20,
) -> Outcome:
    """Handles one event. On `message.received` reads the conversation's context, asks the model, and replies (or,
    in suggest mode, stores a draft for a person to approve) or hands the conversation to a person.

    Every write carries an idempotency key derived from the event id, so a delivery that Opus retries acts once.
    Anything else the API answers is raised, and Opus retries the delivery.
    """
    if not isinstance(event, MessageReceivedEvent):
        return Outcome("skipped", f"not handled: {event.type}")
    conversation_id = event.data.conversation.id
    suggest = mode == "suggest"
    context = opus.conversations.context(conversation_id, messages=messages)
    if context.handoff is not None and context.handoff.state == "human" and not suggest:
        return Outcome("skipped", "a person has the conversation")
    capabilities = context.capabilities
    if not capabilities.can_send or "text" not in capabilities.allowed:
        return Outcome("skipped", f"cannot send text now: {capabilities.reason or capabilities.window.state}")
    decision = model(build_input(context, instructions))
    try:
        if isinstance(decision, Ignore):
            return Outcome("skipped", decision.reason)
        if isinstance(decision, Handoff):
            handoff_key: RequestOptions = {"idempotency_key": f"handoff-{event.id}"}
            opus.conversations.handoff(conversation_id, reason=decision.reason, request_options=handoff_key)
            return Outcome("handed_off", decision.reason)
        options: RequestOptions = {"idempotency_key": f"reply-{event.id}"}
        to, text = conversation_id, decision.text
        if suggest:
            reply = opus.messages.create(conversation=to, text=text, mode="suggest", request_options=options)
        else:
            reply = opus.messages.create(conversation=to, text=text, request_options=options)
        return Outcome("suggested" if suggest else "replied", reply.id)
    except OpusAPIError as error:
        if error.code in FINAL_CODES:
            return Outcome("skipped", f"{error.code}: {error.hint or error.message}")
        raise
