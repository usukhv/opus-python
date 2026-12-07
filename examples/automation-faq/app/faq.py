"""What the starter does with an event: answer from the FAQ when it is sure, else hand the conversation to a person."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

from opus import Event, Opus, OpusAPIError, RequestOptions
from opus.types import MessageReceivedEvent

from .store import Hit, VectorStore
from .text import normalize, sms_segments

FINAL_CODES = {"conversation_handed_off", "agents_paused", "conversation_cap_exceeded", "outside_window"}
"""Codes that end the delivery without a retry: the API refused on purpose, and a retry would be refused the same
way."""

HOLD_MESSAGE = "Таны асуултыг манай ажилтанд дамжууллаа, удахгүй хариулна."
"""Sent before a handoff when no answer is good enough (one UCS-2 SMS segment)."""

# Asking for a person, normalized (ү as у, й as и). Whole words for the short "хүн" (a stem would also find
# "хүнс", food), word starts for the longer stems.
PERSON_WORDS = frozenset({"хун", "хунтэи", "хуни", "хуний", "хунээр", "agent", "someone"})
PERSON_STEMS = ("ажилтан", "ажилтн", "оператор", "менежер", "human", "operator", "person")


@dataclass(frozen=True)
class Settings:
    """How sure the search must be. `threshold`: the best score to answer at all. `margin`: how far the best entry
    must lead the next one, so a question two entries fit about equally goes to a person. `sms_max_segments`:
    on SMS the entry's short answer is sent when the full one would take more segments."""

    threshold: float = 0.55
    margin: float = 0.08
    sms_max_segments: int = 1

    @classmethod
    def from_env(cls) -> Settings:
        default = cls()
        return cls(
            threshold=float(os.environ.get("FAQ_THRESHOLD", default.threshold)),
            margin=float(os.environ.get("FAQ_MARGIN", default.margin)),
            sms_max_segments=int(os.environ.get("FAQ_SMS_MAX_SEGMENTS", default.sms_max_segments)),
        )


@dataclass(frozen=True)
class Outcome:
    action: Literal["answered", "handed_off", "skipped"]
    detail: str
    hit: Hit | None = None


def asks_for_a_person(text: str) -> bool:
    """Whether the text asks for a person ("хүнтэй ярих", "ажилтан", "operator", ...)."""
    words = normalize(text).split()
    return any(word in PERSON_WORDS or word.startswith(PERSON_STEMS) for word in words)


def answer_for(hit: Hit, channel: str, settings: Settings) -> str:
    """The entry's answer, or its short `sms` answer on SMS when the full one would take too many segments."""
    if channel == "sms" and hit.entry.sms and sms_segments(hit.entry.answer).segments > settings.sms_max_segments:
        return hit.entry.sms
    return hit.entry.answer


def decide(store: VectorStore, text: str, settings: Settings) -> tuple[Hit | None, str]:
    """The hit to answer with, or None and why not."""
    hits = store.search(text, k=2)
    if not hits:
        return None, "the FAQ is empty"
    best = hits[0]
    if best.score < settings.threshold:
        return None, f"best match {best.entry.id} scored {best.score:.2f}, below {settings.threshold:.2f}"
    if len(hits) > 1 and best.score - hits[1].score < settings.margin:
        runner = hits[1]
        return None, (
            f"{best.entry.id} ({best.score:.2f}) and {runner.entry.id} ({runner.score:.2f}) are too close to choose"
        )
    return best, f"{best.entry.id} scored {best.score:.2f}"


def handle_event(opus: Opus, event: Event, store: VectorStore, settings: Settings | None = None) -> Outcome:
    """Handles one event. On `message.received` with text: stays out when a person has the conversation or no text
    can be sent; hands off at once when the person asks for one; answers from the FAQ when the best entry scores
    at least `threshold` and leads the next by `margin`; otherwise sends a short holding message and hands off.

    Writes carry `faq-<event id>`, `faq-hold-<event id>` and `handoff-<event id>` idempotency keys, so a delivery
    that Opus retries acts once. Any other API error is raised, and Opus retries the delivery.
    """
    settings = settings or Settings()
    if not isinstance(event, MessageReceivedEvent):
        return Outcome("skipped", f"not handled: {event.type}")
    message = event.data.object
    if not message.text.strip():
        return Outcome("skipped", "no text (an attachment, a reaction or a referral)")
    conversation_id = event.data.conversation.id
    context = opus.conversations.context(conversation_id, messages=1)
    if context.handoff is not None and context.handoff.state == "human":
        return Outcome("skipped", "a person has the conversation")
    capabilities = context.capabilities
    if not capabilities.can_send or "text" not in capabilities.allowed:
        return Outcome("skipped", f"cannot send text now: {capabilities.reason or capabilities.window.state}")

    def send(text: str, key: str) -> None:
        options: RequestOptions = {"idempotency_key": key}
        opus.messages.create(conversation=conversation_id, text=text, request_options=options)

    def handoff(reason: str) -> None:
        options: RequestOptions = {"idempotency_key": f"handoff-{event.id}"}
        opus.conversations.handoff(conversation_id, reason=reason, request_options=options)

    try:
        if asks_for_a_person(message.text):
            handoff("The customer asked for a person.")
            return Outcome("handed_off", "asked for a person")
        hit, why = decide(store, message.text, settings)
        if hit is not None:
            send(answer_for(hit, message.channel or "", settings), f"faq-{event.id}")
            return Outcome("answered", why, hit)
        send(HOLD_MESSAGE, f"faq-hold-{event.id}")
        handoff(f"No FAQ answer: {why}.")
        return Outcome("handed_off", why)
    except OpusAPIError as error:
        if error.code in FINAL_CODES:
            return Outcome("skipped", f"{error.code}: {error.hint or error.message}")
        raise
