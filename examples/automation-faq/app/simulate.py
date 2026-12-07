"""Makes a simulated person write to a simulated account of your test mode.

    uv run python -m app.simulate "Хүргэлт хэд хоног вэ?"
    uv run python -m app.simulate --channel messenger "QPay-ээр төлж болох уу?"

The Telegram bot by default, the Facebook Page with `--channel messenger`. Opus then delivers `message.received` to
your registered endpoint, and the starter answers it. Needs an opus_test_ key.
"""

from __future__ import annotations

import argparse

from opus import Opus

ACCOUNT_TYPES = {"telegram": "telegram", "messenger": "facebook_page"}


def simulate(opus: Opus, text: str = "Хүргэлт хэд хоног вэ?", channel: str = "telegram") -> str:
    accounts = opus.accounts.list(provider=ACCOUNT_TYPES[channel]).data
    if not accounts:
        raise SystemExit(
            f"No {channel} account in this key's test mode. Use an opus_test_ key of an organization with test mode."
        )
    account = accounts[0]
    queued = opus.test_helpers.simulate_message(account_id=account.id, name="Болд", text=text)
    return f"{queued.kind} from {queued.from_ or 'a simulated person'} queued for {account.id}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("text", nargs="?", default="Хүргэлт хэд хоног вэ?")
    parser.add_argument("--channel", choices=sorted(ACCOUNT_TYPES), default="telegram")
    args = parser.parse_args()
    with Opus() as client:
        print(simulate(client, args.text, args.channel))
