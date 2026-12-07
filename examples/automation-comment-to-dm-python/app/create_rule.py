"""Creates the comment-to-DM rule with OPUS_API_KEY (it needs automations:write and automations:read), dry-runs it
and enables it.

    uv run python -m app.create_rule [acct_...]

Without an account id it takes the test Instagram account of the key's test mode. KEYWORDS (comma separated) and
DM_TEXT change the rule; DISCLOSURE_TEXT turns on the account's bot disclosure.
"""

from __future__ import annotations

import os
import sys

from opus import Opus

from .rule import set_up_rule
from .simulate import test_instagram_account


def main() -> None:
    with Opus() as opus:
        account_id = sys.argv[1] if len(sys.argv) > 1 else test_instagram_account(opus)
        keywords = [k.strip() for k in os.environ.get("KEYWORDS", "").split(",") if k.strip()]
        result = set_up_rule(
            opus,
            account_id,
            keywords=keywords or None,
            dm_text=os.environ.get("DM_TEXT") or None,
            disclosure=os.environ.get("DISCLOSURE_TEXT") or None,
        )
    for check in result.test.checks:
        print(f"check {check.condition}: {'passed' if check.passed else 'failed'} ({check.detail})")
    for action in result.test.actions:
        print(f"action {action.index} {action.type}: would {action.would}")
    if result.enabled:
        print(f"enabled {result.rule.id}; start the server with AUTOMATION_ID={result.rule.id}")
    else:
        print(f"left {result.rule.id} disabled: {result.reason}")


if __name__ == "__main__":
    main()
