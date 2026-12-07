"""Makes a simulated person write to the simulated Telegram bot of your test mode.

    uv run python -m app.simulate "Is my order ready?"

Opus then delivers `message.received` to your registered endpoint, and the agent answers it. Needs an opus_test_ key.
"""

from __future__ import annotations

import sys

from opus import Opus


def simulate(opus: Opus, text: str = "Is my order ready?") -> str:
    bots = opus.accounts.list(provider="telegram").data
    if not bots:
        raise SystemExit(
            "No Telegram account in this key's test mode. Use an opus_test_ key of an organization with test mode."
        )
    bot = bots[0]
    queued = opus.test_helpers.simulate_message(account_id=bot.id, name="Bold", text=text)
    return f"{queued.kind} from {queued.from_ or 'a simulated person'} queued for {bot.id}"


if __name__ == "__main__":
    with Opus() as client:
        print(simulate(client, *sys.argv[1:2]))
