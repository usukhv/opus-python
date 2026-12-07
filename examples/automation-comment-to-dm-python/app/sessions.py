"""What the starter remembers of a conversation a rule started: the reply token redeemed from the run's grant and
whether the person already got the bot disclosure. In memory, for one process; keep it in Redis or your database
when you run several, and never log the token."""

from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class Session:
    conversation_id: str
    run_id: str
    token: str
    """The reply token: a key for this one conversation (read it, send to it, hand it off)."""
    token_id: str
    expires_at: float
    """Seconds since the epoch; the API refuses the token after it."""
    disclosed: bool
    """The person got the disclosure already: from the rule's private reply, or from the agent's first message."""


class Sessions:
    def __init__(self) -> None:
        self._by_conversation: dict[str, Session] = {}

    def get(self, conversation_id: str, now: float | None = None) -> Session | None:
        """The session of the conversation while its token is valid; an expired one is dropped."""
        session = self._by_conversation.get(conversation_id)
        if session is not None and session.expires_at <= (time.time() if now is None else now):
            del self._by_conversation[conversation_id]
            return None
        return session

    def has_run(self, run_id: str) -> bool:
        """Whether the run's grant was redeemed already (a retried `automation.matched` delivery)."""
        return any(session.run_id == run_id for session in self._by_conversation.values())

    def set(self, session: Session) -> None:
        self._by_conversation[session.conversation_id] = session

    def delete(self, conversation_id: str) -> None:
        self._by_conversation.pop(conversation_id, None)
