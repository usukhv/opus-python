"""What the starter does with an event: redeem a rule run's reply grant, then answer follow-ups with an agent."""

from __future__ import annotations

from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime

from opus import Event, Opus, OpusAPIError
from opus.toolkit import Toolkit
from opus.types import (
    AutomationActionFailedEvent,
    AutomationMatchedEvent,
    AutomationSkippedEvent,
    MessageReceivedEvent,
)

from .agent import AGENT_TOOLS, AgentOutcome, ModelUnavailableError, run_agent_turn
from .chat import ChatFn
from .sessions import Session, Sessions

ClientFor = Callable[[str], Opus]
"""The client of a reply token."""


@dataclass(frozen=True)
class Outcome:
    action: str
    """`redeemed`, `replied`, `handed_off`, `noted` or `skipped`."""
    detail: str


@dataclass
class Handler:
    """Handles one event at a time:

    - `automation.matched` with a `reply_grant`: redeems the grant for a reply token of the run's conversation,
      once, and keeps it (`Sessions`). The token never appears in an event; this answer is the only one with it.
    - `message.received` in a conversation with a session: the agent answers through a toolkit of that reply token,
      so the model can read, answer and hand off that one conversation and nothing else.
    - `automation.skipped` and `automation.action_failed`: noted, as the rule's own record of what it did not do.

    Anything else is left to the rest of your stack. An unexpected API error is raised, and Opus retries.
    """

    opus: Opus
    """The backend's client. Its key redeems grants, so it needs `inbox:send`; never give it to the model."""
    chat: ChatFn
    sessions: Sessions
    automation_ids: Collection[str] = ()
    """Only runs of these rules start an agent session; every rule with a grant when empty."""
    disclosure: str | None = None
    """Put before the agent's first message when the rule's own message went without the account's disclosure."""
    client_for: ClientFor | None = None

    def handle(self, event: Event) -> Outcome:
        if isinstance(event, AutomationMatchedEvent):
            return self._redeem(event)
        if isinstance(event, AutomationSkippedEvent):
            run = event.data.object
            return Outcome("noted", f"rule {run.automation_id} skipped: {run.reason or 'unknown'}")
        if isinstance(event, AutomationActionFailedEvent):
            failed = event.data.action
            code = failed.error.code if failed.error is not None else failed.reason
            return Outcome("noted", f"{failed.type} failed: {code or 'unknown'}")
        if isinstance(event, MessageReceivedEvent):
            return self._answer(event)
        return Outcome("skipped", f"not handled: {event.type}")

    def _redeem(self, event: AutomationMatchedEvent) -> Outcome:
        run, grant = event.data.object, event.data.reply_grant
        if self.automation_ids and run.automation_id not in self.automation_ids:
            return Outcome("skipped", f"not a rule of this starter: {run.automation_id}")
        if grant is None:
            return Outcome("skipped", "the run has no reply token grant (no notify action)")
        if self.sessions.has_run(run.id):
            return Outcome("skipped", "the grant was redeemed already")
        try:
            token = self.opus.automations.redeem_reply_grant(run.id)
        except OpusAPIError as error:
            # Redeemed by an earlier delivery whose answer was lost, or expired: nothing to retry.
            if error.code == "invalid_transition":
                return Outcome("skipped", f"the grant cannot be redeemed: {error}")
            raise
        if not token.token:
            raise RuntimeError("the redeemed grant carried no token")
        expires_at = datetime.fromisoformat(token.expires_at.replace("Z", "+00:00")).timestamp()
        disclosed = any(action.disclosed for action in run.actions)
        self.sessions.set(Session(grant.conversation_id, run.id, token.token, token.id, expires_at, disclosed))
        return Outcome("redeemed", f"{grant.conversation_id} until {token.expires_at}")

    def _client(self, token: str) -> Opus:
        if self.client_for is not None:
            return self.client_for(token)
        return Opus(token, base_url=self.opus.base_url)

    def _answer(self, event: MessageReceivedEvent) -> Outcome:
        conversation_id = event.data.conversation.id
        session = self.sessions.get(conversation_id)
        if session is None:
            return Outcome("skipped", "no reply token for this conversation (not started by the rule, or expired)")
        toolkit = Toolkit.for_key(self._client(session.token), include=AGENT_TOOLS)
        disclosure = None if session.disclosed else self.disclosure
        try:
            outcome: AgentOutcome = run_agent_turn(
                toolkit, self.chat, conversation_id=conversation_id, event_id=event.id, disclosure=disclosure
            )
        except ModelUnavailableError:
            # The model failed every attempt: a person answers instead of silence.
            reason = "the assistant is unavailable"
            args = {"conversation_id": conversation_id, "reason": reason, "idempotency_key": f"handoff-{event.id}"}
            if not toolkit.call("request_handoff", args).ok:
                raise
            self.sessions.delete(conversation_id)
            return Outcome("handed_off", reason)
        if outcome.disclosed:
            session.disclosed = True
        if outcome.action == "handed_off":
            self.sessions.delete(conversation_id)
        return Outcome(outcome.action, outcome.detail)
