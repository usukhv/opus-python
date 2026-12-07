"""The comment-to-DM rule, and its setup: created disabled, dry-run, enabled only when it would run."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from opus import Opus
from opus.types import Automation, AutomationActionParams, AutomationCreateParams, AutomationMatchParams, AutomationTest

DEFAULT_KEYWORDS = ["price", "how much", "үнэ"]
DEFAULT_DM = "Thanks for your comment! Our prices are at https://example.com/prices. Reply here if you have a question."


def comment_to_dm_rule(
    account_id: str,
    *,
    keywords: Sequence[str] | None = None,
    posts: Sequence[str] | None = None,
    dm_text: str | None = None,
    tag: str = "commented_price",
    grant_seconds: int = 3600,
) -> AutomationCreateParams:
    """The rule: on a comment with one of the keywords, send the commenter one private reply, tag their contact,
    and give the run a reply token grant (`notify`) so the agent can answer what they write back. Created disabled:
    it is enabled once a dry run says it would run.

    keywords match at the start of a word, ignoring case and accents; posts are platform post ids (none means
    every post of the account); grant_seconds (60 to 3600) is how long the grant can be redeemed and the token's
    lifetime.
    """
    match: AutomationMatchParams = {
        "keywords": list(keywords or DEFAULT_KEYWORDS),
        "keyword_mode": "contains",
        "accounts": [account_id],
    }
    if posts:
        match["posts"] = list(posts)
    actions: list[AutomationActionParams] = [
        {"type": "private_reply", "text": dm_text or DEFAULT_DM},
        {"type": "tag", "tags": [tag]},
        {"type": "notify", "reply_token": True, "expires_in": grant_seconds},
    ]
    return {
        "name": "Comment to DM (starter)",
        "on": "comment.received",
        "status": "disabled",
        "match": match,
        "actions": actions,
        "metadata": {"starter": "comment-to-dm"},
    }


@dataclass(frozen=True)
class SetupResult:
    rule: Automation
    test: AutomationTest
    enabled: bool
    reason: str | None = None
    """Why the rule stayed disabled, when it did."""


def set_up_rule(
    opus: Opus,
    account_id: str,
    *,
    keywords: Sequence[str] | None = None,
    posts: Sequence[str] | None = None,
    dm_text: str | None = None,
    disclosure: str | None = None,
    sample_text: str | None = None,
) -> SetupResult:
    """Sets the account's disclosure (when asked), creates the rule disabled, dry-runs it on a sample comment, and
    enables it only when the dry run says it would run with every action. A rule that would not stays disabled,
    with the reason, for you to fix with `PATCH /v1/automations/{id}`."""
    if disclosure:
        opus.accounts.update_automation_settings(
            account_id, disclosure={"enabled": True, "text": disclosure, "when": "first_automated_message"}
        )
    params = comment_to_dm_rule(account_id, keywords=keywords, posts=posts, dm_text=dm_text)
    rule = opus.automations.create(**params)
    keyword = (list(keywords or DEFAULT_KEYWORDS) or ["price"])[0]
    test = opus.automations.test(
        rule.id, sample={"account_id": account_id, "text": sample_text or f"What is the {keyword}?"}
    )
    failing = next((action for action in test.actions if action.would != "run"), None)
    if not test.would_run or failing is not None:
        if failing is not None:
            reason = f"{failing.type} would {failing.would}: {failing.reason or failing.detail}"
        else:
            reason = test.reason or "no_match"
        return SetupResult(rule, test, enabled=False, reason=reason)
    return SetupResult(opus.automations.enable(rule.id), test, enabled=True)
