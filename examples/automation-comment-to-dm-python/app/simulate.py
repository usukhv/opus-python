"""Plays a commenter and their reply in test mode.

    uv run python -m app.simulate comment "What is the price?"   # the rule DMs them
    uv run python -m app.simulate reply "Do you deliver to Darkhan?"   # the agent answers

Needs an opus_test_ key.
"""

from __future__ import annotations

import sys

from opus import Opus
from opus.types import SimulateCommentParams, SimulateMessageParams

PERSON = "100000077"
"""The simulated person: the same id comments and then writes, so both land with the same contact."""


def test_instagram_account(opus: Opus) -> str:
    """The test Instagram account of this key's test mode."""
    accounts = opus.accounts.list(provider="instagram_login").data
    if not accounts:
        raise SystemExit(
            "No Instagram account in this key's test mode. Use an opus_test_ key of an organization with test mode."
        )
    return accounts[0].id


def simulate(opus: Opus, kind: str, text: str) -> str:
    """`comment`: the simulated person comments under a post of the test Instagram account. `reply`: the same
    person writes in the DM conversation."""
    account_id = test_instagram_account(opus)
    # `from` is a Python keyword, so the params go as a dict.
    if kind == "comment":
        comment: SimulateCommentParams = {"account_id": account_id, "from": PERSON, "name": "bold.mn", "text": text}
        queued = opus.test_helpers.simulate_comment(**comment)
    else:
        message: SimulateMessageParams = {"account_id": account_id, "from": PERSON, "name": "bold.mn", "text": text}
        queued = opus.test_helpers.simulate_message(**message)
    return f"{queued.kind} from {queued.from_ or PERSON} queued for {account_id}"


if __name__ == "__main__":
    kind = "reply" if sys.argv[1:2] == ["reply"] else "comment"
    default = "What is the price?" if kind == "comment" else "Do you deliver to Darkhan?"
    with Opus() as client:
        print(simulate(client, kind, sys.argv[2] if len(sys.argv) > 2 else default))
