"""Every namespace method against its operation: method, path, query, body, idempotency and the returned model.

The same table runs against the sync and the async client.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any, NamedTuple

import pytest

from opus import (
    AsyncOpus,
    AsyncPage,
    ConflictError,
    InternalServerError,
    NotFoundError,
    Opus,
    OpusModel,
    Page,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
)
from opus import types as t
from opus._generated.models import AdInsightList, SmsEstimate
from opus._generated.operations import OPERATIONS, OperationId

from .helpers import async_client, client, json_response, list_body, mock_api, problem, sample

AnyClient = Any  # Opus or AsyncOpus: the namespaces have the same shape.


class Case(NamedTuple):
    operation: OperationId
    call: Callable[[AnyClient], Any]
    path: str
    model: type[OpusModel]
    body: dict[str, Any] | None = None
    query: dict[str, str] | None = None


TEMPLATE: t.WhatsAppConversationStartParams = {
    "to": "+97699112233",
    "template": {"name": "order_ready", "language": "en"},
}

CASES: list[Case] = [
    # Platform core.
    Case("getMe", lambda o: o.me.retrieve(), "/me", t.Me),
    Case(
        "createWorkspace",
        lambda o: o.workspaces.create(external_id="c-42", name="Blue Sky"),
        "/workspaces",
        t.Workspace,
        {"external_id": "c-42", "name": "Blue Sky"},
    ),
    Case("getWorkspace", lambda o: o.workspaces.retrieve("ws_1"), "/workspaces/ws_1", t.Workspace),
    Case("listWorkspaces", lambda o: o.workspaces.list(limit=5), "/workspaces", t.Workspace, None, {"limit": "5"}),
    Case(
        "createApiKey",
        lambda o: o.api_keys.create(scopes=["inbox:read"], kind="agent"),
        "/api-keys",
        t.CreatedApiKey,
        {"scopes": ["inbox:read"], "kind": "agent"},
    ),
    Case("listApiKeys", lambda o: o.api_keys.list(), "/api-keys", t.ApiKey, None, {}),
    Case("listApiKeyPresets", lambda o: o.api_keys.presets(), "/api-keys/presets", t.ApiKeyPresetList, None, {}),
    Case("revokeApiKey", lambda o: o.api_keys.revoke("key_1"), "/api-keys/key_1", t.ApiKey),
    Case(
        "createWebhookEndpoint",
        lambda o: o.webhooks.endpoints.create(url="https://example.com/hooks", event_types=["*"]),
        "/webhooks/endpoints",
        t.CreatedWebhookEndpoint,
        {"url": "https://example.com/hooks", "event_types": ["*"]},
    ),
    Case("listWebhookEndpoints", lambda o: o.webhooks.endpoints.list(), "/webhooks/endpoints", t.WebhookEndpoint),
    Case(
        "disableWebhookEndpoint",
        lambda o: o.webhooks.endpoints.disable("we_1"),
        "/webhooks/endpoints/we_1",
        t.WebhookEndpoint,
    ),
    Case(
        "enableWebhookEndpoint",
        lambda o: o.webhooks.endpoints.enable("we_1"),
        "/webhooks/endpoints/we_1/enable",
        t.WebhookEndpoint,
    ),
    Case(
        "listWebhookDeliveries",
        lambda o: o.webhooks.deliveries.list(status="dead"),
        "/webhooks/deliveries",
        t.WebhookDelivery,
        None,
        {"status": "dead"},
    ),
    Case(
        "redeliverWebhookDelivery",
        lambda o: o.webhooks.deliveries.redeliver("whd_1"),
        "/webhooks/deliveries/whd_1/redeliver",
        t.WebhookDelivery,
    ),
    Case("sendTestWebhookEvent", lambda o: o.webhooks.send_test_event(), "/webhooks/test", t.TestPingEvent),
    Case(
        "updateWebhookEndpoint",
        lambda o: o.webhooks.endpoints.update("we_1", description="orders", event_types=["message.received"]),
        "/webhooks/endpoints/we_1",
        t.WebhookEndpoint,
        {"description": "orders", "event_types": ["message.received"]},
    ),
    Case(
        "rotateWebhookEndpointSecret",
        lambda o: o.webhooks.endpoints.rotate_secret("we_1", overlap_seconds=3600),
        "/webhooks/endpoints/we_1/rotate-secret",
        t.CreatedWebhookEndpoint,
        {"overlap_seconds": 3600},
    ),
    Case(
        "getWebhookEndpointStats",
        lambda o: o.webhooks.endpoints.stats("we_1", granularity="day", since="2026-11-01"),
        "/webhooks/endpoints/we_1/stats",
        t.WebhookEndpointStats,
        None,
        {"granularity": "day", "since": "2026-11-01"},
    ),
    Case(
        "listEvents",
        lambda o: o.events.list(type="test.ping", limit=10),
        "/events",
        t.TestPingEvent,
        None,
        {"type": "test.ping", "limit": "10"},
    ),
    Case("getEvent", lambda o: o.events.retrieve("evt_1"), "/events/evt_1", t.TestPingEvent),
    Case(
        "getAnalyticsSummary",
        lambda o: o.analytics.summary(since="2026-11-12", until="2026-11-13", granularity="hour"),
        "/analytics/summary",
        t.AnalyticsSummary,
        None,
        {"since": "2026-11-12", "until": "2026-11-13", "granularity": "hour"},
    ),
    Case(
        "listAnalyticsRequests",
        lambda o: o.analytics.requests(group_by="api_key", api_key_id="key_1"),
        "/analytics/requests",
        t.AnalyticsRequestBucketList,
        None,
        {"group_by": "api_key", "api_key_id": "key_1"},
    ),
    Case(
        "listAnalyticsMessages",
        lambda o: o.analytics.messages(channel="telegram"),
        "/analytics/messages",
        t.AnalyticsMessageBucketList,
        None,
        {"channel": "telegram"},
    ),
    Case(
        "listAnalyticsWebhooks",
        lambda o: o.analytics.webhooks(since="2026-11-07", granularity="day"),
        "/analytics/webhooks",
        t.AnalyticsWebhookEndpointTotalsList,
        None,
        {"since": "2026-11-07", "granularity": "day"},
    ),
    Case(
        "listAnalyticsAutomations",
        lambda o: o.analytics.automations(group_by="automation", automation_id="aut_1"),
        "/analytics/automations",
        t.AnalyticsAutomationBucketList,
        None,
        {"group_by": "automation", "automation_id": "aut_1"},
    ),
    Case(
        "listAnalyticsBroadcasts",
        lambda o: o.analytics.broadcasts(group_by="broadcast", broadcast_id="bcast_1", channel="telegram"),
        "/analytics/broadcasts",
        t.AnalyticsBroadcastBucketList,
        None,
        {"group_by": "broadcast", "broadcast_id": "bcast_1", "channel": "telegram"},
    ),
    Case(
        "listAuditEntries",
        lambda o: o.audit.list(action="api_key.created"),
        "/audit",
        t.AuditEntry,
        None,
        {"action": "api_key.created"},
    ),
    Case(
        "listRequests", lambda o: o.requests.list(status="5xx"), "/requests", t.LoggedRequest, None, {"status": "5xx"}
    ),
    Case("getRequest", lambda o: o.requests.retrieve("req_1"), "/requests/req_1", t.LoggedRequest),
    Case(
        "getUsage", lambda o: o.usage.retrieve(group_by="kind"), "/usage", t.UsageTotalList, None, {"group_by": "kind"}
    ),
    # Billing (B1, B2).
    Case("getBillingBalance", lambda o: o.billing.balance(), "/billing/balance", t.BillingBalance),
    Case(
        "listBillingUsage",
        lambda o: o.billing.usage(since="2026-11-01"),
        "/billing/usage",
        t.BillingUsageList,
        None,
        {"since": "2026-11-01"},
    ),
    Case(
        "setBillingSpendLimit",
        lambda o: o.billing.set_spend_limit(monthly_limit=100000),
        "/billing/spend_limit",
        t.BillingBalance,
        {"monthly_limit": 100000},
    ),
    Case(
        "getBillingWorkspaceSpendLimit",
        lambda o: o.billing.workspace_spend_limit("ws_1"),
        "/billing/workspaces/ws_1/spend_limit",
        t.BillingWorkspaceSpendLimit,
    ),
    Case(
        "setBillingWorkspaceSpendLimit",
        lambda o: o.billing.set_workspace_spend_limit("ws_1", monthly_limit=20000),
        "/billing/workspaces/ws_1/spend_limit",
        t.BillingWorkspaceSpendLimit,
        {"monthly_limit": 20000},
    ),
    # Payment rails (B3, B4): payments are read only.
    Case(
        "listBillingPayments",
        lambda o: o.billing.list_payments(limit=20),
        "/billing/payments",
        t.BillingPayment,
        None,
        {"limit": "20"},
    ),
    Case(
        "getBillingPayment", lambda o: o.billing.retrieve_payment("pay_1"), "/billing/payments/pay_1", t.BillingPayment
    ),
    # Plans (B5): read only.
    Case("getBillingSubscription", lambda o: o.billing.subscription(), "/billing/subscription", t.BillingSubscription),
    # e-barimt (E1).
    Case(
        "createEbarimtMerchant",
        lambda o: o.ebarimt.create_merchant(
            tin="96200190874", name="Duo Studio", district_code="3506", classification_code="8414100"
        ),
        "/ebarimt/merchants",
        t.EbarimtMerchant,
        {"tin": "96200190874", "name": "Duo Studio", "district_code": "3506", "classification_code": "8414100"},
    ),
    Case(
        "listEbarimtMerchants",
        lambda o: o.ebarimt.list_merchants(status="active"),
        "/ebarimt/merchants",
        t.EbarimtMerchant,
        None,
        {"status": "active"},
    ),
    Case(
        "getEbarimtMerchant",
        lambda o: o.ebarimt.retrieve_merchant("emr_1"),
        "/ebarimt/merchants/emr_1",
        t.EbarimtMerchant,
    ),
    Case(
        "createEbarimtMerchantVerification",
        lambda o: o.ebarimt.create_merchant_verification("emr_1", registration_number="0190874"),
        "/ebarimt/merchants/emr_1/verification",
        t.EbarimtMerchantVerification,
        {"registration_number": "0190874"},
    ),
    Case(
        "getEbarimtTaxpayer", lambda o: o.ebarimt.taxpayer("7277609"), "/ebarimt/taxpayers/7277609", t.EbarimtTaxpayer
    ),
    Case(
        "createEbarimtReceipt",
        lambda o: o.ebarimt.issue_receipt(merchant_id="emr_1", amount=180000, name="Guitar lesson"),
        "/ebarimt/receipts",
        t.EbarimtReceipt,
        {"merchant_id": "emr_1", "amount": 180000, "name": "Guitar lesson"},
    ),
    Case(
        "listEbarimtReceipts",
        lambda o: o.ebarimt.list_receipts(merchant_id="emr_1"),
        "/ebarimt/receipts",
        t.EbarimtReceipt,
        None,
        {"merchant_id": "emr_1"},
    ),
    Case(
        "getEbarimtReceipt", lambda o: o.ebarimt.retrieve_receipt("erc_1"), "/ebarimt/receipts/erc_1", t.EbarimtReceipt
    ),
    Case(
        "voidEbarimtReceipt",
        lambda o: o.ebarimt.void_receipt("erc_1"),
        "/ebarimt/receipts/erc_1/void",
        t.EbarimtReceipt,
    ),
    Case(
        "cancelEbarimtVoidRequest",
        lambda o: o.ebarimt.cancel_void_request("erc_1"),
        "/ebarimt/receipts/erc_1/void_request/cancel",
        t.EbarimtReceipt,
    ),
    # Accounts and connect.
    Case(
        "listAccounts",
        lambda o: o.accounts.list(workspace_id="ws_1", status="active"),
        "/accounts",
        t.Account,
        None,
        {"workspace_id": "ws_1", "status": "active"},
    ),
    Case("getAccount", lambda o: o.accounts.retrieve("acct_1"), "/accounts/acct_1", t.Account),
    Case(
        "getAccountLink",
        lambda o: o.accounts.link("acct_1", ref="summer_sale"),
        "/accounts/acct_1/link",
        t.AccountLink,
        None,
        {"ref": "summer_sale"},
    ),
    Case(
        "updateAccount",
        lambda o: o.accounts.update("acct_1", conversions_dataset_id="123"),
        "/accounts/acct_1",
        t.Account,
        {"conversions_dataset_id": "123"},
    ),
    Case("disconnectAccount", lambda o: o.accounts.disconnect("acct_1"), "/accounts/acct_1", t.Account),
    Case(
        "connectDiscordBot",
        lambda o: o.accounts.connect_discord(workspace_id="ws_1", bot_token="abc.def.ghi"),
        "/accounts/discord",
        t.Account,
        {"workspace_id": "ws_1", "bot_token": "abc.def.ghi"},
    ),
    Case(
        "connectSlackApp",
        lambda o: o.accounts.connect_slack(workspace_id="ws_1", bot_token="xoxb-1", signing_secret="s"),
        "/accounts/slack",
        t.Account,
        {"workspace_id": "ws_1", "bot_token": "xoxb-1", "signing_secret": "s"},
    ),
    Case(
        "connectTelegramBot",
        lambda o: o.accounts.connect_telegram(workspace_id="ws_1", bot_token="123:abc"),
        "/accounts/telegram",
        t.Account,
        {"workspace_id": "ws_1", "bot_token": "123:abc"},
    ),
    Case(
        "connectLineChannel",
        lambda o: o.accounts.connect_line(workspace_id="ws_1", channel_id="2001234567", channel_secret="0" * 32),
        "/accounts/line",
        t.Account,
        {"workspace_id": "ws_1", "channel_id": "2001234567", "channel_secret": "0" * 32},
    ),
    Case(
        "connectViberBot",
        lambda o: o.accounts.connect_viber(workspace_id="ws_1", auth_token="4453b6ac12345678-e02c5f12174805f9"),
        "/accounts/viber",
        t.Account,
        {"workspace_id": "ws_1", "auth_token": "4453b6ac12345678-e02c5f12174805f9"},
    ),
    Case(
        "connectTeamsBot",
        lambda o: o.accounts.connect_teams(
            workspace_id="ws_1", app_id="app", app_password="secret", tenant_id="tenant"
        ),
        "/accounts/teams",
        t.Account,
        {"workspace_id": "ws_1", "app_id": "app", "app_password": "secret", "tenant_id": "tenant"},
    ),
    Case(
        "getMessagingProfile",
        lambda o: o.accounts.retrieve_messaging_profile("acct_1"),
        "/accounts/acct_1/messaging-profile",
        t.MessagingProfile,
    ),
    Case(
        "putMessagingProfile",
        lambda o: o.accounts.update_messaging_profile(
            "acct_1", commands=[{"command": "start", "description": "Start"}]
        ),
        "/accounts/acct_1/messaging-profile",
        t.MessagingProfile,
        {"commands": [{"command": "start", "description": "Start"}]},
    ),
    Case(
        "createConnectSession",
        lambda o: o.connect.sessions.create(
            workspace_id="ws_1", providers=["facebook"], redirect_url="https://example.com/done"
        ),
        "/connect/sessions",
        t.CreatedConnectSession,
        {"workspace_id": "ws_1", "providers": ["facebook"], "redirect_url": "https://example.com/done"},
    ),
    Case(
        "getConnectSession", lambda o: o.connect.sessions.retrieve("cs_1"), "/connect/sessions/cs_1", t.ConnectSession
    ),
    # Inbox.
    Case(
        "listConversations",
        lambda o: o.conversations.list(account_id="acct_1", sort="last_message_at"),
        "/conversations",
        t.Conversation,
        None,
        {"account_id": "acct_1", "sort": "last_message_at"},
    ),
    Case("getConversation", lambda o: o.conversations.retrieve("conv_1"), "/conversations/conv_1", t.Conversation),
    Case(
        "updateConversation",
        lambda o: o.conversations.update("conv_1", metadata={"order_id": "A-1"}),
        "/conversations/conv_1",
        t.Conversation,
        {"metadata": {"order_id": "A-1"}},
    ),
    Case(
        "markConversationRead",
        lambda o: o.conversations.mark_read("conv_1"),
        "/conversations/conv_1/read",
        t.Conversation,
    ),
    Case(
        "createMessage",
        lambda o: o.messages.create(
            channel="sms", to="+97699112233", text="Hello", channel_data={"channel": "sms"}, wait=5, include="raw"
        ),
        "/messages",
        t.Message,
        {"channel": "sms", "to": "+97699112233", "text": "Hello", "channel_data": {"channel": "sms"}},
        {"wait": "5", "include": "raw"},
    ),
    Case(
        "getConversationContext",
        lambda o: o.conversations.context("conv_1", messages=10),
        "/conversations/conv_1/context",
        t.ConversationContext,
        None,
        {"messages": "10"},
    ),
    Case(
        "listContacts",
        lambda o: o.contacts.list(phone="+97699112233"),
        "/contacts",
        t.Contact,
        None,
        {"phone": "+97699112233"},
    ),
    Case("getContact", lambda o: o.contacts.retrieve("ct_1"), "/contacts/ct_1", t.Contact),
    Case(
        "updateContact",
        lambda o: o.contacts.update("ct_1", metadata={"crm": "1"}),
        "/contacts/ct_1",
        t.Contact,
        {"metadata": {"crm": "1"}},
    ),
    # The audience (C8).
    Case(
        "addContactTags",
        lambda o: o.contacts.add_tags("ct_1", tags=["vip"]),
        "/contacts/ct_1/tags",
        t.Contact,
        {"tags": ["vip"]},
    ),
    Case("removeContactTag", lambda o: o.contacts.remove_tag("ct_1", "vip"), "/contacts/ct_1/tags/vip", t.Contact),
    Case(
        "bulkTagContacts",
        lambda o: o.contacts.bulk_tag(segment_id="seg_1", add=["promo"]),
        "/contacts/bulk-tag",
        t.ContactBulkTag,
        {"segment_id": "seg_1", "add": ["promo"]},
    ),
    Case(
        "listContactSubscriptions",
        lambda o: o.contacts.list_subscriptions("ct_1"),
        "/contacts/ct_1/subscriptions",
        t.ContactSubscriptionList,
    ),
    Case(
        "setContactSubscriptions",
        lambda o: o.contacts.set_subscriptions("ct_1", subscriptions=[{"channel": "sms", "state": "opted_out"}]),
        "/contacts/ct_1/subscriptions",
        t.ContactSubscriptionList,
        {"subscriptions": [{"channel": "sms", "state": "opted_out"}]},
    ),
    Case("deleteContact", lambda o: o.contacts.delete("ct_1"), "/contacts/ct_1", t.DeletedContact),
    Case(
        "listContactNotes",
        lambda o: o.contacts.list_notes("ct_1", limit=10),
        "/contacts/ct_1/notes",
        t.ContactNote,
        None,
        {"limit": "10"},
    ),
    Case(
        "createContactNote",
        lambda o: o.contacts.create_note("ct_1", body="Prefers a call after 6 pm.", trusted=False),
        "/contacts/ct_1/notes",
        t.ContactNote,
        {"body": "Prefers a call after 6 pm.", "trusted": False},
    ),
    Case(
        "deleteContactNote",
        lambda o: o.contacts.delete_note("ct_1", "cnote_1"),
        "/contacts/ct_1/notes/cnote_1",
        t.ContactNote,
    ),
    Case(
        "createContactImport",
        lambda o: o.contacts.imports.create(csv="phone\n+97699112233\n"),
        "/contacts/imports",
        t.ContactImport,
        {"csv": "phone\n+97699112233\n"},
    ),
    Case(
        "getContactImport",
        lambda o: o.contacts.imports.retrieve("ctimp_1"),
        "/contacts/imports/ctimp_1",
        t.ContactImport,
    ),
    Case(
        "createContactField",
        lambda o: o.contact_fields.create(key="plan", label="Plan", type="string"),
        "/contact_fields",
        t.ContactField,
        {"key": "plan", "label": "Plan", "type": "string"},
    ),
    Case("listContactFields", lambda o: o.contact_fields.list(), "/contact_fields", t.ContactField, None, {}),
    Case("getContactField", lambda o: o.contact_fields.retrieve("cfld_1"), "/contact_fields/cfld_1", t.ContactField),
    Case(
        "updateContactField",
        lambda o: o.contact_fields.update("cfld_1", label="Plan"),
        "/contact_fields/cfld_1",
        t.ContactField,
        {"label": "Plan"},
    ),
    Case("deleteContactField", lambda o: o.contact_fields.delete("cfld_1"), "/contact_fields/cfld_1", t.ContactField),
    Case(
        "createSegment",
        lambda o: o.segments.create(name="VIP", filter={"tags": {"all": ["vip"]}}),
        "/segments",
        t.Segment,
        {"name": "VIP", "filter": {"tags": {"all": ["vip"]}}},
    ),
    Case("listSegments", lambda o: o.segments.list(), "/segments", t.Segment, None, {}),
    Case("getSegment", lambda o: o.segments.retrieve("seg_1"), "/segments/seg_1", t.Segment),
    Case(
        "updateSegment",
        lambda o: o.segments.update("seg_1", name="VIPs"),
        "/segments/seg_1",
        t.Segment,
        {"name": "VIPs"},
    ),
    Case("deleteSegment", lambda o: o.segments.delete("seg_1"), "/segments/seg_1", t.Segment),
    Case(
        "listSegmentContacts",
        lambda o: o.segments.list_contacts("seg_1"),
        "/segments/seg_1/contacts",
        t.Contact,
        None,
        {},
    ),
    # Automation rules.
    Case(
        "createAutomation",
        lambda o: o.automations.create(
            name="Price comments",
            on="comment.received",
            match={"keywords": ["price"], "posts": ["1_2"]},
            actions=[{"type": "private_reply", "text": "Our prices"}, {"type": "tag", "tags": ["asked_price"]}],
        ),
        "/automations",
        t.Automation,
        {
            "name": "Price comments",
            "on": "comment.received",
            "match": {"keywords": ["price"], "posts": ["1_2"]},
            "actions": [{"type": "private_reply", "text": "Our prices"}, {"type": "tag", "tags": ["asked_price"]}],
        },
    ),
    Case(
        "listAutomations",
        lambda o: o.automations.list(status="enabled", on="comment.received"),
        "/automations",
        t.Automation,
        None,
        {"status": "enabled", "on": "comment.received"},
    ),
    Case("getAutomation", lambda o: o.automations.retrieve("aut_1"), "/automations/aut_1", t.Automation),
    Case(
        "updateAutomation",
        lambda o: o.automations.update("aut_1", match={"keywords": ["price", "cost"]}),
        "/automations/aut_1",
        t.Automation,
        {"match": {"keywords": ["price", "cost"]}},
    ),
    Case("deleteAutomation", lambda o: o.automations.delete("aut_1"), "/automations/aut_1", t.Automation),
    Case("enableAutomation", lambda o: o.automations.enable("aut_1"), "/automations/aut_1/enable", t.Automation),
    Case("disableAutomation", lambda o: o.automations.disable("aut_1"), "/automations/aut_1/disable", t.Automation),
    Case(
        "testAutomation",
        lambda o: o.automations.test("aut_1", sample={"account_id": "acct_1", "text": "price?"}),
        "/automations/aut_1/test",
        t.AutomationTest,
        {"sample": {"account_id": "acct_1", "text": "price?"}},
    ),
    Case(
        "listAutomationRuns",
        lambda o: o.automations.list_runs("aut_1", status="skipped"),
        "/automations/aut_1/runs",
        t.AutomationRun,
        None,
        {"status": "skipped"},
    ),
    Case(
        "getAutomationStats",
        lambda o: o.automations.stats("aut_1", since="2026-11-01"),
        "/automations/aut_1/stats",
        t.AutomationStats,
        None,
        {"since": "2026-11-01"},
    ),
    Case(
        "listAutomationVersions",
        lambda o: o.automations.list_versions("aut_1", limit=2),
        "/automations/aut_1/versions",
        t.AutomationVersion,
        None,
        {"limit": "2"},
    ),
    Case(
        "getAutomationSettings",
        lambda o: o.accounts.retrieve_automation_settings("acct_1"),
        "/accounts/acct_1/automation-settings",
        t.AutomationSettings,
    ),
    Case(
        "putAutomationSettings",
        lambda o: o.accounts.update_automation_settings(
            "acct_1",
            disclosure={"enabled": True, "text": "This is an automated reply."},
            private_replies_per_hour=300,
        ),
        "/accounts/acct_1/automation-settings",
        t.AutomationSettings,
        {"disclosure": {"enabled": True, "text": "This is an automated reply."}, "private_replies_per_hour": 300},
    ),
    # Broadcasts (C9).
    Case(
        "createBroadcast",
        lambda o: o.broadcasts.create(
            channel="telegram",
            account="acct_1",
            audience={"tags": {"all": ["vip"]}},
            text="Hi {{name|there}}",
            quick_replies=[{"title": "Small", "payload": "SIZE_S"}],
            buttons=[{"type": "url", "title": "Size guide", "url": "https://shop.example.com/sizes"}],
            channel_data={"channel": "telegram", "remove_keyboard": False},
        ),
        "/broadcasts",
        t.Broadcast,
        {
            "channel": "telegram",
            "account": "acct_1",
            "audience": {"tags": {"all": ["vip"]}},
            "text": "Hi {{name|there}}",
            "quick_replies": [{"title": "Small", "payload": "SIZE_S"}],
            "buttons": [{"type": "url", "title": "Size guide", "url": "https://shop.example.com/sizes"}],
            "channel_data": {"channel": "telegram", "remove_keyboard": False},
        },
    ),
    Case(
        "dryRunBroadcast",
        lambda o: o.broadcasts.dry_run(channel="sms", audience={"contact_ids": ["ct_1"]}, text="Ready"),
        "/broadcasts/dry-run",
        t.BroadcastDryRun,
        {"channel": "sms", "audience": {"contact_ids": ["ct_1"]}, "text": "Ready"},
    ),
    Case(
        "listBroadcasts",
        lambda o: o.broadcasts.list(status="completed"),
        "/broadcasts",
        t.Broadcast,
        None,
        {"status": "completed"},
    ),
    Case("getBroadcast", lambda o: o.broadcasts.retrieve("bcast_1"), "/broadcasts/bcast_1", t.Broadcast),
    Case(
        "listBroadcastRecipients",
        lambda o: o.broadcasts.list_recipients("bcast_1", status="skipped"),
        "/broadcasts/bcast_1/recipients",
        t.BroadcastRecipient,
        None,
        {"status": "skipped"},
    ),
    Case("cancelBroadcast", lambda o: o.broadcasts.cancel("bcast_1"), "/broadcasts/bcast_1/cancel", t.Broadcast),
    Case("approveBroadcast", lambda o: o.broadcasts.approve("bcast_1"), "/broadcasts/bcast_1/approve", t.Broadcast),
    # Approvals (A1).
    Case(
        "listApprovals",
        lambda o: o.approvals.list(status="pending", kind="message_draft"),
        "/approvals",
        t.Approval,
        None,
        {"status": "pending", "kind": "message_draft"},
    ),
    Case("getApproval", lambda o: o.approvals.retrieve("apr_1"), "/approvals/apr_1", t.Approval),
    Case(
        "approveApproval",
        lambda o: o.approvals.approve("apr_1", edited_text="Thanks, it ships tomorrow."),
        "/approvals/apr_1/approve",
        t.Approval,
        {"edited_text": "Thanks, it ships tomorrow."},
    ),
    Case(
        "rejectApproval",
        lambda o: o.approvals.reject("apr_1", note="The price is wrong."),
        "/approvals/apr_1/reject",
        t.Approval,
        {"note": "The price is wrong."},
    ),
    # Notification routes (A4).
    Case(
        "createNotificationRoute",
        lambda o: o.notification_routes.create(account_id="acct_1", channel_ref="C0123", kinds=["approval"]),
        "/notification_routes",
        t.NotificationRoute,
        {"account_id": "acct_1", "channel_ref": "C0123", "kinds": ["approval"]},
    ),
    Case(
        "listNotificationRoutes",
        lambda o: o.notification_routes.list(workspace_id="ws_1", account_id="acct_1"),
        "/notification_routes",
        t.NotificationRoute,
        None,
        {"workspace_id": "ws_1", "account_id": "acct_1"},
    ),
    Case(
        "getNotificationRoute",
        lambda o: o.notification_routes.retrieve("nroute_1"),
        "/notification_routes/nroute_1",
        t.NotificationRoute,
    ),
    Case(
        "updateNotificationRoute",
        lambda o: o.notification_routes.update("nroute_1", agent_ids=None),
        "/notification_routes/nroute_1",
        t.NotificationRoute,
        {"agent_ids": None},
    ),
    Case(
        "deleteNotificationRoute",
        lambda o: o.notification_routes.delete("nroute_1"),
        "/notification_routes/nroute_1",
        t.NotificationRoute,
    ),
    # Team chat (A5 T1).
    Case(
        "listTeamMembers",
        lambda o: o.team.members.list(workspace_id="ws_1"),
        "/team/members",
        t.TeamMemberList,
        None,
        {"workspace_id": "ws_1"},
    ),
    Case(
        "createTeamChannel",
        lambda o: o.team.channels.create(workspace_id="ws_1", kind="public", name="support"),
        "/team/channels",
        t.TeamChannel,
        {"workspace_id": "ws_1", "kind": "public", "name": "support"},
    ),
    Case(
        "listTeamChannels",
        lambda o: o.team.channels.list(kind="dm", include_archived=True),
        "/team/channels",
        t.TeamChannel,
        None,
        {"kind": "dm", "include_archived": "true"},
    ),
    Case("getTeamChannel", lambda o: o.team.channels.retrieve("tch_1"), "/team/channels/tch_1", t.TeamChannel),
    Case(
        "updateTeamChannel",
        lambda o: o.team.channels.update("tch_1", topic=""),
        "/team/channels/tch_1",
        t.TeamChannel,
        {"topic": ""},
    ),
    Case(
        "listTeamChannelMembers",
        lambda o: o.team.channels.list_members("tch_1"),
        "/team/channels/tch_1/members",
        t.TeamChannelMemberList,
    ),
    Case(
        "addTeamChannelMember",
        lambda o: o.team.channels.add_member("tch_1", member="agt_1"),
        "/team/channels/tch_1/members",
        t.TeamChannelMember,
        {"member": "agt_1"},
    ),
    Case(
        "removeTeamChannelMember",
        lambda o: o.team.channels.remove_member("tch_1", "usr_1"),
        "/team/channels/tch_1/members/usr_1",
        t.TeamChannelMember,
    ),
    Case(
        "postTeamMessage",
        lambda o: o.team.messages.create("tch_1", text="<@agt_1> can you check order 1042?"),
        "/team/channels/tch_1/messages",
        t.TeamMessage,
        {"text": "<@agt_1> can you check order 1042?"},
    ),
    Case(
        "listTeamMessages",
        lambda o: o.team.messages.list("tch_1", limit=20),
        "/team/channels/tch_1/messages",
        t.TeamMessage,
        None,
        {"limit": "20"},
    ),
    Case("getTeamMessage", lambda o: o.team.messages.retrieve("tmsg_1"), "/team/messages/tmsg_1", t.TeamMessage),
    Case(
        "editTeamMessage",
        lambda o: o.team.messages.update("tmsg_1", text="Order 1043, sorry."),
        "/team/messages/tmsg_1",
        t.TeamMessage,
        {"text": "Order 1043, sorry."},
    ),
    Case("deleteTeamMessage", lambda o: o.team.messages.delete("tmsg_1"), "/team/messages/tmsg_1", t.TeamMessage),
    Case(
        "listTeamReplies",
        lambda o: o.team.messages.list_replies("tmsg_1"),
        "/team/messages/tmsg_1/replies",
        t.TeamMessage,
        None,
        {},
    ),
    Case(
        "chooseTeamCard",
        lambda o: o.team.messages.choose("tmsg_1", option=1),
        "/team/messages/tmsg_1/choose",
        t.TeamMessage,
        {"option": 1},
    ),
    Case(
        "addTeamReaction",
        lambda o: o.team.messages.add_reaction("tmsg_1", name="done"),
        "/team/messages/tmsg_1/reactions",
        t.TeamReaction,
        {"name": "done"},
    ),
    Case(
        "removeTeamReaction",
        lambda o: o.team.messages.remove_reaction("tmsg_1", "done"),
        "/team/messages/tmsg_1/reactions/done",
        t.TeamReaction,
    ),
    Case(
        "markTeamChannelRead",
        lambda o: o.team.channels.mark_read("tch_1", message_id="tmsg_1"),
        "/team/channels/tch_1/read",
        t.TeamChannelMember,
        {"message_id": "tmsg_1"},
    ),
    Case(
        "createDigestSubscription",
        lambda o: o.team.digest_subscriptions.create(
            workspace_id="ws_1", local_time="08:30", timezone="Asia/Ulaanbaatar", channels=["team_dm", "email"]
        ),
        "/team/digest_subscriptions",
        t.DigestSubscription,
        {
            "workspace_id": "ws_1",
            "local_time": "08:30",
            "timezone": "Asia/Ulaanbaatar",
            "channels": ["team_dm", "email"],
        },
    ),
    Case(
        "listDigestSubscriptions",
        lambda o: o.team.digest_subscriptions.list(workspace_id="ws_1"),
        "/team/digest_subscriptions",
        t.DigestSubscription,
        None,
        {"workspace_id": "ws_1"},
    ),
    Case(
        "getDigestSubscription",
        lambda o: o.team.digest_subscriptions.retrieve("dsub_1"),
        "/team/digest_subscriptions/dsub_1",
        t.DigestSubscription,
    ),
    Case(
        "updateDigestSubscription",
        lambda o: o.team.digest_subscriptions.update("dsub_1", agent_id=None),
        "/team/digest_subscriptions/dsub_1",
        t.DigestSubscription,
        {"agent_id": None},
    ),
    Case(
        "deleteDigestSubscription",
        lambda o: o.team.digest_subscriptions.delete("dsub_1"),
        "/team/digest_subscriptions/dsub_1",
        t.DigestSubscription,
    ),
    Case(
        "listTeamMentions",
        lambda o: o.team.mentions.list(mentioned="agt_1"),
        "/team/mentions",
        t.TeamMention,
        None,
        {"mentioned": "agt_1"},
    ),
    # Task board (A5 T3).
    Case(
        "createTask",
        lambda o: o.tasks.create(
            workspace_id="ws_1", title="Refund order 1042", source={"type": "conversation", "id": "conv_1"}
        ),
        "/tasks",
        t.Task,
        {"workspace_id": "ws_1", "title": "Refund order 1042", "source": {"type": "conversation", "id": "conv_1"}},
    ),
    Case(
        "listTasks",
        lambda o: o.tasks.list(state_category="todo", closed=False, assignee="agt_1"),
        "/tasks",
        t.Task,
        None,
        {"state_category": "todo", "closed": "false", "assignee": "agt_1"},
    ),
    Case("getTask", lambda o: o.tasks.retrieve("task_1"), "/tasks/task_1", t.Task),
    Case(
        "updateTask",
        lambda o: o.tasks.update("task_1", assignee=None, state_category="done"),
        "/tasks/task_1",
        t.Task,
        {"assignee": None, "state_category": "done"},
    ),
    Case("deleteTask", lambda o: o.tasks.delete("task_1"), "/tasks/task_1", t.Task),
    Case(
        "mergeTask",
        lambda o: o.tasks.merge("task_1", into="task_2"),
        "/tasks/task_1/merge",
        t.Task,
        {"into": "task_2"},
    ),
    Case(
        "listTaskComments",
        lambda o: o.tasks.list_comments("task_1"),
        "/tasks/task_1/comments",
        t.TaskComment,
        None,
        {},
    ),
    Case(
        "addTaskComment",
        lambda o: o.tasks.add_comment("task_1", text="<@usr_1> refunded."),
        "/tasks/task_1/comments",
        t.TaskComment,
        {"text": "<@usr_1> refunded."},
    ),
    Case(
        "listTaskActivity",
        lambda o: o.tasks.list_activity("task_1", limit=50),
        "/tasks/task_1/activity",
        t.TaskActivity,
        None,
        {"limit": "50"},
    ),
    Case(
        "listTaskStates",
        lambda o: o.task_states.list(workspace_id="ws_1"),
        "/task_states",
        t.TaskStateList,
        None,
        {"workspace_id": "ws_1"},
    ),
    Case(
        "createTaskState",
        lambda o: o.task_states.create(workspace_id="ws_1", name="Waiting", category="in_progress"),
        "/task_states",
        t.TaskState,
        {"workspace_id": "ws_1", "name": "Waiting", "category": "in_progress"},
    ),
    Case(
        "updateTaskState",
        lambda o: o.task_states.update("tst_1", position=2),
        "/task_states/tst_1",
        t.TaskState,
        {"position": 2},
    ),
    Case("deleteTaskState", lambda o: o.task_states.delete("tst_1"), "/task_states/tst_1", t.TaskState),
    # Chat forms (F1).
    Case(
        "createForm",
        lambda o: o.forms.create(
            name="Sign-up", kind="form", questions=[{"key": "email", "type": "email", "title": "Your email?"}]
        ),
        "/forms",
        t.Form,
        {"name": "Sign-up", "kind": "form", "questions": [{"key": "email", "type": "email", "title": "Your email?"}]},
    ),
    Case("listForms", lambda o: o.forms.list(status="published"), "/forms", t.Form, None, {"status": "published"}),
    Case("getForm", lambda o: o.forms.retrieve("form_1"), "/forms/form_1", t.Form),
    Case(
        "updateForm", lambda o: o.forms.update("form_1", name="Renamed"), "/forms/form_1", t.Form, {"name": "Renamed"}
    ),
    Case("archiveForm", lambda o: o.forms.archive("form_1"), "/forms/form_1", t.Form),
    Case("publishForm", lambda o: o.forms.publish("form_1"), "/forms/form_1/publish", t.Form),
    Case("listFormVersions", lambda o: o.forms.list_versions("form_1"), "/forms/form_1/versions", t.FormVersion),
    Case(
        "testForm",
        lambda o: o.forms.test("form_1", channel="sms", answers=[{"question": "email", "text": "a@b.mn"}]),
        "/forms/form_1/test",
        t.FormTestResult,
        {"channel": "sms", "answers": [{"question": "email", "text": "a@b.mn"}]},
    ),
    Case(
        "startFormSession",
        lambda o: o.forms.start_session("form_1", conversation="conv_1"),
        "/forms/form_1/sessions",
        t.FormSession,
        {"conversation": "conv_1"},
    ),
    Case("getFormSession", lambda o: o.form_sessions.retrieve("fses_1"), "/form_sessions/fses_1", t.FormSession),
    Case(
        "cancelFormSession", lambda o: o.form_sessions.cancel("fses_1"), "/form_sessions/fses_1/cancel", t.FormSession
    ),
    Case(
        "listFormResponses",
        lambda o: o.form_responses.list(form="form_1"),
        "/form_responses",
        t.FormResponse,
        None,
        {"form": "form_1"},
    ),
    Case("getFormResponse", lambda o: o.form_responses.retrieve("fres_1"), "/form_responses/fres_1", t.FormResponse),
    # Knowledge bases (KB1-KB2).
    Case(
        "createKnowledgeBase",
        lambda o: o.knowledge.bases.create(workspace_id="ws_1", name="Help"),
        "/knowledge/bases",
        t.KnowledgeBase,
        {"workspace_id": "ws_1", "name": "Help"},
    ),
    Case("listKnowledgeBases", lambda o: o.knowledge.bases.list(), "/knowledge/bases", t.KnowledgeBase),
    Case("getKnowledgeBase", lambda o: o.knowledge.bases.retrieve("kb_1"), "/knowledge/bases/kb_1", t.KnowledgeBase),
    Case(
        "updateKnowledgeBase",
        lambda o: o.knowledge.bases.update("kb_1", name="FAQ"),
        "/knowledge/bases/kb_1",
        t.KnowledgeBase,
        {"name": "FAQ"},
    ),
    Case("deleteKnowledgeBase", lambda o: o.knowledge.bases.delete("kb_1"), "/knowledge/bases/kb_1", t.KnowledgeBase),
    Case(
        "searchKnowledgeBase",
        lambda o: o.knowledge.bases.search("kb_1", query="Хэдэн цагт ажилладаг вэ?", limit=3),
        "/knowledge/bases/kb_1/search",
        t.KnowledgeSearchResult,
        {"query": "Хэдэн цагт ажилладаг вэ?", "limit": 3},
    ),
    Case(
        "createKnowledgeDocument",
        lambda o: o.knowledge.documents.create("kb_1", url="https://shop.example/help.pdf"),
        "/knowledge/bases/kb_1/documents",
        t.KnowledgeDocument,
        {"url": "https://shop.example/help.pdf"},
    ),
    Case(
        "listKnowledgeDocuments",
        lambda o: o.knowledge.documents.list("kb_1", status="failed"),
        "/knowledge/bases/kb_1/documents",
        t.KnowledgeDocument,
        None,
        {"status": "failed"},
    ),
    Case(
        "getKnowledgeDocument",
        lambda o: o.knowledge.documents.retrieve("kb_1", "kdoc_1"),
        "/knowledge/bases/kb_1/documents/kdoc_1",
        t.KnowledgeDocument,
    ),
    Case(
        "reindexKnowledgeDocument",
        lambda o: o.knowledge.documents.reindex("kb_1", "kdoc_1"),
        "/knowledge/bases/kb_1/documents/kdoc_1/reindex",
        t.KnowledgeDocument,
    ),
    Case(
        "deleteKnowledgeDocument",
        lambda o: o.knowledge.documents.delete("kb_1", "kdoc_1"),
        "/knowledge/bases/kb_1/documents/kdoc_1",
        t.KnowledgeDocument,
    ),
    # The agent channel (AC1, PR3).
    Case(
        "createAgentIdentity",
        lambda o: o.agent_identities.create(kind="api", name="Desk"),
        "/agent_identities",
        t.AgentIdentity,
        {"kind": "api", "name": "Desk"},
    ),
    Case(
        "listAgentIdentities",
        lambda o: o.agent_identities.list(kind="a2a"),
        "/agent_identities",
        t.AgentIdentity,
        None,
        {"kind": "a2a"},
    ),
    Case(
        "getAgentIdentity", lambda o: o.agent_identities.retrieve("agt_1"), "/agent_identities/agt_1", t.AgentIdentity
    ),
    Case(
        "updateAgentIdentity",
        lambda o: o.agent_identities.update("agt_1", rotate_inbound_token=True),
        "/agent_identities/agt_1",
        t.AgentIdentity,
        {"rotate_inbound_token": True},
    ),
    Case(
        "deleteAgentIdentity", lambda o: o.agent_identities.delete("agt_1"), "/agent_identities/agt_1", t.AgentIdentity
    ),
    Case(
        "createAgentCall",
        lambda o: o.agent_calls.create(to="agt_2", text="hi"),
        "/agent_calls",
        t.AgentCall,
        {"to": "agt_2", "text": "hi"},
    ),
    # Hosted agents (AG1, AG3).
    Case(
        "createHostedAgent",
        lambda o: o.ai.agents.create(name="Shop", mode="suggest", model="claude-haiku-5-5", instructions="Answer."),
        "/ai/agents",
        t.HostedAgent,
        {"name": "Shop", "mode": "suggest", "model": "claude-haiku-5-5", "instructions": "Answer."},
    ),
    Case(
        "listHostedAgents",
        lambda o: o.ai.agents.list(status="enabled"),
        "/ai/agents",
        t.HostedAgent,
        None,
        {"status": "enabled"},
    ),
    Case("getHostedAgent", lambda o: o.ai.agents.retrieve("agt_1"), "/ai/agents/agt_1", t.HostedAgent),
    Case(
        "updateHostedAgent",
        lambda o: o.ai.agents.update("agt_1", mode="auto"),
        "/ai/agents/agt_1",
        t.HostedAgent,
        {"mode": "auto"},
    ),
    Case(
        "employHostedAgent",
        lambda o: o.ai.agents.employ("agt_1", action="pause"),
        "/ai/agents/agt_1/employment",
        t.HostedAgent,
        {"action": "pause"},
    ),
    Case("deleteHostedAgent", lambda o: o.ai.agents.delete("agt_1"), "/ai/agents/agt_1", t.HostedAgent),
    Case(
        "listHostedAgentRuns",
        lambda o: o.ai.agents.list_runs("agt_1", status="failed"),
        "/ai/agents/agt_1/runs",
        t.AgentRun,
        None,
        {"status": "failed"},
    ),
    Case(
        "getHostedAgentApprovalStats",
        lambda o: o.ai.agents.approval_stats("agt_1", threshold=0.6),
        "/ai/agents/agt_1/approval_stats",
        t.AgentApprovalStats,
        None,
        {"threshold": "0.6"},
    ),
    Case(
        "createAgentSchedule",
        lambda o: o.ai.agents.create_schedule(
            "agt_1",
            cron="0 9 * * 1",
            timezone="Asia/Ulaanbaatar",
            target={"type": "segment", "segment_id": "seg_1"},
            prompt="Remind them of the open order.",
        ),
        "/ai/agents/agt_1/schedules",
        t.AgentSchedule,
        {
            "cron": "0 9 * * 1",
            "timezone": "Asia/Ulaanbaatar",
            "target": {"type": "segment", "segment_id": "seg_1"},
            "prompt": "Remind them of the open order.",
        },
    ),
    Case(
        "listAgentSchedules",
        lambda o: o.ai.agents.list_schedules("agt_1", limit=5),
        "/ai/agents/agt_1/schedules",
        t.AgentSchedule,
        None,
        {"limit": "5"},
    ),
    Case(
        "getAgentSchedule",
        lambda o: o.ai.agent_schedules.retrieve("agsch_1"),
        "/ai/agent_schedules/agsch_1",
        t.AgentSchedule,
    ),
    Case(
        "updateAgentSchedule",
        lambda o: o.ai.agent_schedules.update("agsch_1", enabled=False),
        "/ai/agent_schedules/agsch_1",
        t.AgentSchedule,
        {"enabled": False},
    ),
    Case(
        "deleteAgentSchedule",
        lambda o: o.ai.agent_schedules.delete("agsch_1"),
        "/ai/agent_schedules/agsch_1",
        t.AgentSchedule,
    ),
    Case(
        "listAgentSuggestions",
        lambda o: o.ai.agents.list_suggestions("agt_1", status="open"),
        "/ai/agents/agt_1/suggestions",
        t.AgentSuggestion,
        None,
        {"status": "open"},
    ),
    Case(
        "getAgentSuggestion",
        lambda o: o.ai.agent_suggestions.retrieve("agsug_1"),
        "/ai/agent_suggestions/agsug_1",
        t.AgentSuggestion,
    ),
    Case(
        "acceptAgentSuggestion",
        lambda o: o.ai.agent_suggestions.accept("agsug_1", eval_id="agteval_1"),
        "/ai/agent_suggestions/agsug_1/accept",
        t.AgentSuggestion,
        {"eval_id": "agteval_1"},
    ),
    Case(
        "dismissAgentSuggestion",
        lambda o: o.ai.agent_suggestions.dismiss("agsug_1"),
        "/ai/agent_suggestions/agsug_1/dismiss",
        t.AgentSuggestion,
    ),
    Case(
        "createAgentMemory",
        lambda o: o.ai.memories.create(body="The warehouse closes at 17:00 on Saturdays."),
        "/ai/memories",
        t.AgentMemory,
        {"body": "The warehouse closes at 17:00 on Saturdays."},
    ),
    Case(
        "listAgentMemories",
        lambda o: o.ai.memories.list(status="proposed", agent_id="agt_1"),
        "/ai/memories",
        t.AgentMemory,
        None,
        {"status": "proposed", "agent_id": "agt_1"},
    ),
    Case("getAgentMemory", lambda o: o.ai.memories.retrieve("mem_1"), "/ai/memories/mem_1", t.AgentMemory),
    Case(
        "updateAgentMemory",
        lambda o: o.ai.memories.update("mem_1", expires_at=None),
        "/ai/memories/mem_1",
        t.AgentMemory,
        {"expires_at": None},
    ),
    Case("deleteAgentMemory", lambda o: o.ai.memories.delete("mem_1"), "/ai/memories/mem_1", t.AgentMemory),
    Case(
        "decideAgentMemory",
        lambda o: o.ai.memories.decide("mem_1", decision="pin"),
        "/ai/memories/mem_1/decide",
        t.AgentMemory,
        {"decision": "pin"},
    ),
    Case("getHostedAgentRun", lambda o: o.ai.agent_runs.retrieve("agtrun_1"), "/ai/agent_runs/agtrun_1", t.AgentRun),
    Case(
        "createAgentEval",
        lambda o: o.ai.agents.create_eval("agt_1", name="Hours", cases=[{"question": "Open on Sunday?"}]),
        "/ai/agents/agt_1/evals",
        t.AgentEval,
        {"name": "Hours", "cases": [{"question": "Open on Sunday?"}]},
    ),
    Case("listAgentEvals", lambda o: o.ai.agents.list_evals("agt_1"), "/ai/agents/agt_1/evals", t.AgentEval),
    Case("getAgentEval", lambda o: o.ai.agent_evals.retrieve("agteval_1"), "/ai/agent_evals/agteval_1", t.AgentEval),
    Case("deleteAgentEval", lambda o: o.ai.agent_evals.delete("agteval_1"), "/ai/agent_evals/agteval_1", t.AgentEval),
    Case(
        "startAgentEvalRun",
        lambda o: o.ai.agent_evals.run("agteval_1"),
        "/ai/agent_evals/agteval_1/runs",
        t.AgentEvalRun,
    ),
    Case(
        "listAgentEvalRuns",
        lambda o: o.ai.agent_evals.list_runs("agteval_1"),
        "/ai/agent_evals/agteval_1/runs",
        t.AgentEvalRun,
    ),
    Case(
        "getAgentEvalRun",
        lambda o: o.ai.agent_eval_runs.retrieve("agtevrun_1"),
        "/ai/agent_eval_runs/agtevrun_1",
        t.AgentEvalRun,
    ),
    Case(
        "simulateFormAnswer",
        lambda o: o.test_helpers.simulate_form_answer("fses_1", option=0),
        "/test_helpers/form_sessions/fses_1/answer",
        t.SimulatedEvent,
        {"option": 0},
    ),
    Case(
        "simulateInboundSms",
        lambda o: o.test_helpers.simulate_inbound_sms(from_="+97699112233", text="PRICE", workspace_id="ws_1"),
        "/test_helpers/sms/inbound",
        t.SmsKeywordResult,
        {"from": "+97699112233", "text": "PRICE", "workspace_id": "ws_1"},
    ),
    # Agent primitives (C4, part 2).
    Case(
        "handoffConversation",
        lambda o: o.conversations.handoff("conv_1", reason="asks for a person", assignee="ops-1"),
        "/conversations/conv_1/handoff",
        t.ConversationHandoffResult,
        {"reason": "asks for a person", "assignee": "ops-1"},
    ),
    Case(
        "resumeConversation",
        lambda o: o.conversations.resume("conv_1", assignee="key_1"),
        "/conversations/conv_1/resume",
        t.ConversationHandoffResult,
        {"assignee": "key_1"},
    ),
    # Conversation outcomes (A2).
    Case(
        "getConversationOutcome",
        lambda o: o.conversations.outcome("conv_1"),
        "/conversations/conv_1/outcome",
        t.ConversationOutcome,
    ),
    Case(
        "resolveConversation",
        lambda o: o.conversations.resolve("conv_1", note="answered"),
        "/conversations/conv_1/resolve",
        t.ConversationOutcomeResult,
        {"note": "answered"},
    ),
    Case(
        "reopenConversation",
        lambda o: o.conversations.reopen("conv_1"),
        "/conversations/conv_1/reopen",
        t.ConversationOutcomeResult,
    ),
    Case(
        "updateWorkspace",
        lambda o: o.workspaces.update("ws_1", outcome_rules={"resolve_after_hours": 24}),
        "/workspaces/ws_1",
        t.Workspace,
        {"outcome_rules": {"resolve_after_hours": 24}},
    ),
    Case(
        "listAnalyticsOutcomes",
        lambda o: o.analytics.outcomes(granularity="day"),
        "/analytics/outcomes",
        t.AnalyticsOutcomeBucketList,
        None,
        {"granularity": "day"},
    ),
    Case(
        "approveMessage",
        lambda o: o.messages.approve("msg_1", text="Edited", wait=5),
        "/messages/msg_1/approve",
        t.Message,
        {"text": "Edited"},
        {"wait": "5"},
    ),
    Case(
        "rejectMessage",
        lambda o: o.messages.reject("msg_1", reason="no"),
        "/messages/msg_1/reject",
        t.Message,
        {"reason": "no"},
    ),
    Case(
        "createReplyToken",
        lambda o: o.reply_tokens.create("conv_1", expires_in=600),
        "/conversations/conv_1/reply-tokens",
        t.ReplyToken,
        {"expires_in": 600},
    ),
    Case("revokeReplyToken", lambda o: o.reply_tokens.revoke("key_2"), "/reply-tokens/key_2", t.ReplyToken),
    Case(
        "redeemAutomationReplyGrant",
        lambda o: o.automations.redeem_reply_grant("autrun_1"),
        "/automation-runs/autrun_1/reply-tokens",
        t.ReplyToken,
    ),
    Case("getAgentControls", lambda o: o.agents.retrieve(), "/agents", t.AgentControls),
    Case(
        "pauseAgents", lambda o: o.agents.pause(reason="loops"), "/agents/pause", t.AgentControls, {"reason": "loops"}
    ),
    Case("resumeAgents", lambda o: o.agents.resume(), "/agents/resume", t.AgentControls),
    Case(
        "sendSmsOtp",
        lambda o: o.sms.otp.send(to="+97699112233", length=6),
        "/sms/otp",
        t.SmsOtp,
        {"to": "+97699112233", "length": 6},
    ),
    Case(
        "verifySmsOtp",
        lambda o: o.sms.otp.verify(id="otp_1", code="123456"),
        "/sms/otp/verify",
        t.SmsOtp,
        {"id": "otp_1", "code": "123456"},
    ),
    Case(
        "sendMessage",
        lambda o: o.messages.send("conv_1", text="Hello", wait=5),
        "/conversations/conv_1/messages",
        t.Message,
        {"text": "Hello"},
        {"wait": "5"},
    ),
    Case("getMessage", lambda o: o.messages.retrieve("msg_1"), "/messages/msg_1", t.Message),
    Case(
        "listMessages",
        lambda o: o.messages.list("conv_1", limit=50),
        "/conversations/conv_1/messages",
        t.Message,
        None,
        {"limit": "50"},
    ),
    # Posts and comments.
    Case(
        "createPost",
        lambda o: o.posts.create(account_ids=["acct_1"], text="Open at 9"),
        "/posts",
        t.PostGroup,
        {"account_ids": ["acct_1"], "text": "Open at 9"},
    ),
    Case("getPost", lambda o: o.posts.retrieve("post_1"), "/posts/post_1", t.Post),
    Case("listPosts", lambda o: o.posts.list(status="published"), "/posts", t.Post, None, {"status": "published"}),
    Case(
        "updatePost",
        lambda o: o.posts.update("post_1", text="Open at 10"),
        "/posts/post_1",
        t.Post,
        {"text": "Open at 10"},
    ),
    Case("deletePost", lambda o: o.posts.delete("post_1"), "/posts/post_1", t.Post),
    Case(
        "listComments",
        lambda o: o.comments.list(account_id="acct_1", include_hidden=True),
        "/comments",
        t.Comment,
        None,
        {"account_id": "acct_1", "include_hidden": "true"},
    ),
    Case("getComment", lambda o: o.comments.retrieve("cmt_1"), "/comments/cmt_1", t.Comment),
    Case(
        "replyToComment",
        lambda o: o.comments.reply("cmt_1", text="Thank you!"),
        "/comments/cmt_1/replies",
        t.Comment,
        {"text": "Thank you!"},
    ),
    Case(
        "sendPrivateReply",
        lambda o: o.comments.private_reply("cmt_1", text="Hi"),
        "/comments/cmt_1/private-reply",
        t.Message,
        {"text": "Hi"},
    ),
    Case("hideComment", lambda o: o.comments.hide("cmt_1"), "/comments/cmt_1/hide", t.Comment),
    Case("unhideComment", lambda o: o.comments.unhide("cmt_1"), "/comments/cmt_1/unhide", t.Comment),
    Case("deleteComment", lambda o: o.comments.delete("cmt_1"), "/comments/cmt_1", t.Comment),
    # SMS.
    Case(
        "sendSms",
        lambda o: o.sms.messages.send(to="+97699112233", text="4821", category="otp"),
        "/sms/messages",
        t.SmsMessage,
        {"to": "+97699112233", "text": "4821", "category": "otp"},
    ),
    Case("getSmsMessage", lambda o: o.sms.messages.retrieve("sms_1"), "/sms/messages/sms_1", t.SmsMessage),
    Case(
        "listSmsMessages",
        lambda o: o.sms.messages.list(status="failed"),
        "/sms/messages",
        t.SmsMessage,
        None,
        {"status": "failed"},
    ),
    Case(
        "estimateSms",
        lambda o: o.sms.estimate(to="+97699112233", text="4821"),
        "/sms/estimate",
        SmsEstimate,
        {"to": "+97699112233", "text": "4821"},
    ),
    Case("listSmsSenders", lambda o: o.sms.senders.list(), "/sms/senders", t.SmsSenderList),
    Case(
        "addSmsOptOut",
        lambda o: o.sms.opt_outs.add(phone="+97699112233"),
        "/sms/opt-outs",
        t.SmsOptOut,
        {"phone": "+97699112233"},
    ),
    Case("listSmsOptOuts", lambda o: o.sms.opt_outs.list(), "/sms/opt-outs", t.SmsOptOut),
    Case("removeSmsOptOut", lambda o: o.sms.opt_outs.remove("smsopt_1"), "/sms/opt-outs/smsopt_1", t.SmsOptOut),
    # Meta: leads and conversions.
    Case(
        "listLeads", lambda o: o.meta.leads.list(account_id="acct_1"), "/leads", t.Lead, None, {"account_id": "acct_1"}
    ),
    Case(
        "listLeadForms",
        lambda o: o.meta.leads.forms.list("acct_1", limit=10),
        "/accounts/acct_1/lead-forms",
        t.LeadForm,
        None,
        {"limit": "10"},
    ),
    Case(
        "createLeadForm",
        lambda o: o.meta.leads.forms.create(
            "acct_1",
            name="Autumn",
            questions=["full_name", "email"],
            privacy_url="https://example.com/privacy",
            privacy_text="Privacy",
            follow_up_url="https://example.com/thanks",
        ),
        "/accounts/acct_1/lead-forms",
        t.LeadForm,
    ),
    Case(
        "archiveLeadForm",
        lambda o: o.meta.leads.forms.archive("acct_1", "880001"),
        "/accounts/acct_1/lead-forms/880001/archive",
        t.LeadForm,
    ),
    Case(
        "getLeadFormSettings",
        lambda o: o.meta.leads.forms.get_settings("acct_1", "880001"),
        "/accounts/acct_1/lead-forms/880001/settings",
        t.LeadFormSettings,
    ),
    Case(
        "putLeadFormSettings",
        lambda o: o.meta.leads.forms.put_settings("acct_1", "880001", scores={"guests": {"large": 30}}),
        "/accounts/acct_1/lead-forms/880001/settings",
        t.LeadFormSettings,
        {"scores": {"guests": {"large": 30}}},
    ),
    Case(
        "listLeadFormLeads",
        lambda o: o.meta.leads.forms.list_leads("acct_1", "form_9"),
        "/accounts/acct_1/lead-forms/form_9/leads",
        t.PlatformLead,
    ),
    Case(
        "sendConversionEvent",
        lambda o: o.meta.conversions.send("conv_1", event_name="Purchase", value=25000, currency="MNT"),
        "/conversations/conv_1/events",
        t.ConversionEvent,
        {"event_name": "Purchase", "value": 25000, "currency": "MNT"},
    ),
    Case(
        "linkConversionsDataset",
        lambda o: o.meta.conversions.link_dataset("acct_1"),
        "/accounts/acct_1/conversions_dataset",
        t.Account,
    ),
    # Meta: ads.
    Case(
        "listAdCampaigns", lambda o: o.meta.ads.campaigns.list("acct_1"), "/accounts/acct_1/ads/campaigns", t.AdObject
    ),
    Case(
        "createAdCampaign",
        lambda o: o.meta.ads.campaigns.create("acct_1", name="Autumn"),
        "/accounts/acct_1/ads/campaigns",
        t.AdObject,
        {"name": "Autumn"},
    ),
    Case("listAdSets", lambda o: o.meta.ads.ad_sets.list("acct_1"), "/accounts/acct_1/ads/adsets", t.AdObject),
    Case(
        "createAdSet",
        lambda o: o.meta.ads.ad_sets.create("acct_1", name="Set", campaign_id="c1", page_id="p1", daily_budget=5000),
        "/accounts/acct_1/ads/adsets",
        t.AdObject,
    ),
    Case("listAds", lambda o: o.meta.ads.ads.list("acct_1"), "/accounts/acct_1/ads/ads", t.AdObject),
    Case(
        "createAd",
        lambda o: o.meta.ads.ads.create("acct_1", name="Ad", adset_id="s1", page_id="p1", post_id="po1"),
        "/accounts/acct_1/ads/ads",
        t.AdObject,
    ),
    Case(
        "listWelcomeMessageFlows",
        lambda o: o.meta.ads.welcome_message_flows.list("acct_1"),
        "/accounts/acct_1/welcome-message-flows",
        t.WelcomeMessageFlowList,
    ),
    Case(
        "createWelcomeMessageFlow",
        lambda o: o.meta.ads.welcome_message_flows.create("acct_1", name="Hi", text="Hello", platforms=["messenger"]),
        "/accounts/acct_1/welcome-message-flows",
        t.WelcomeMessageFlow,
        {"name": "Hi", "text": "Hello", "platforms": ["messenger"]},
    ),
    Case(
        "deleteWelcomeMessageFlow",
        lambda o: o.meta.ads.welcome_message_flows.delete("acct_1", "5566"),
        "/accounts/acct_1/welcome-message-flows/5566",
        t.WelcomeMessageFlowDeleted,
    ),
    Case(
        "updateAdObject",
        lambda o: o.meta.ads.update_object("acct_1", "120210", status="paused"),
        "/accounts/acct_1/ads/objects/120210",
        t.AdObject,
        {"status": "paused"},
    ),
    Case(
        "getAdInsights",
        lambda o: o.meta.ads.insights("acct_1", level="campaign"),
        "/accounts/acct_1/ads/insights",
        AdInsightList,
        None,
        {"level": "campaign"},
    ),
    # Meta: insights.
    Case(
        "getAccountInsights",
        lambda o: o.meta.insights.account("acct_1", metric="reach,views", period="day"),
        "/accounts/acct_1/insights",
        t.MetricList,
        None,
        {"metric": "reach,views", "period": "day"},
    ),
    Case("getPostInsights", lambda o: o.meta.insights.post("post_1"), "/posts/post_1/insights", t.MetricList),
    Case(
        "getPlatformPostInsights",
        lambda o: o.meta.insights.platform_post("acct_1", "1790_1"),
        "/accounts/acct_1/platform-posts/1790_1/insights",
        t.MetricList,
    ),
    Case(
        "listPlatformPosts",
        lambda o: o.meta.insights.list_platform_posts("acct_1"),
        "/accounts/acct_1/platform-posts",
        t.PlatformPost,
    ),
    # Meta: Threads and WhatsApp.
    Case(
        "listThreadsReplies",
        lambda o: o.meta.threads.list_replies("acct_1", "1790"),
        "/accounts/acct_1/threads/1790/replies",
        t.ThreadsReply,
    ),
    Case(
        "listThreadsMentions",
        lambda o: o.meta.threads.list_mentions("acct_1"),
        "/accounts/acct_1/threads/mentions",
        t.ThreadsReply,
    ),
    Case(
        "createThreadsReply",
        lambda o: o.meta.threads.create_reply("acct_1", "1790", text="Thank you!"),
        "/accounts/acct_1/threads/1790/replies",
        t.ThreadsReplyJob,
        {"text": "Thank you!"},
    ),
    Case(
        "getThreadsReplyJob",
        lambda o: o.meta.threads.retrieve_reply_job("acct_1", "trj_1"),
        "/accounts/acct_1/threads/reply-jobs/trj_1",
        t.ThreadsReplyJob,
    ),
    Case(
        "hideThreadsReply",
        lambda o: o.meta.threads.hide_reply("acct_1", "1791"),
        "/accounts/acct_1/threads/replies/1791/hide",
        t.ThreadsReplyVisibility,
    ),
    Case(
        "unhideThreadsReply",
        lambda o: o.meta.threads.unhide_reply("acct_1", "1791"),
        "/accounts/acct_1/threads/replies/1791/unhide",
        t.ThreadsReplyVisibility,
    ),
    Case(
        "getWhatsAppPhone",
        lambda o: o.meta.whatsapp.retrieve_phone("acct_1"),
        "/accounts/acct_1/whatsapp/phone",
        t.WhatsAppPhone,
    ),
    Case(
        "listWhatsAppTemplates",
        lambda o: o.meta.whatsapp.templates.list("acct_1"),
        "/accounts/acct_1/whatsapp/templates",
        t.WhatsAppTemplate,
    ),
    Case(
        "createWhatsAppTemplate",
        lambda o: o.meta.whatsapp.templates.create(
            "acct_1", name="order_ready", category="utility", language="en", components=[{"type": "BODY"}]
        ),
        "/accounts/acct_1/whatsapp/templates",
        t.WhatsAppTemplate,
    ),
    Case(
        "listMessengerTemplates",
        lambda o: o.meta.messenger.templates.list("acct_1"),
        "/accounts/acct_1/messenger/templates",
        t.MessengerTemplate,
    ),
    Case(
        "createMessengerTemplate",
        lambda o: o.meta.messenger.templates.create("acct_1", name="order_update", language="en_US", components=[]),
        "/accounts/acct_1/messenger/templates",
        t.MessengerTemplate,
    ),
    Case(
        "getMessengerTemplate",
        lambda o: o.meta.messenger.templates.retrieve("acct_1", "1290000000000001"),
        "/accounts/acct_1/messenger/templates/1290000000000001",
        t.MessengerTemplate,
    ),
    Case(
        "listMessengerTemplateLibrary",
        lambda o: o.meta.messenger.templates.list_library("acct_1", search="order"),
        "/accounts/acct_1/messenger/template_library",
        t.MessengerLibraryTemplate,
    ),
    Case(
        "startWhatsAppConversation",
        lambda o: o.meta.whatsapp.start_conversation("acct_1", **TEMPLATE),
        "/accounts/acct_1/whatsapp/messages",
        t.WhatsAppConversationStart,
        dict(TEMPLATE),
    ),
    # Test mode.
    Case(
        "simulateInboundMessage",
        lambda o: o.test_helpers.simulate_message(account_id="acct_1", text="hi", from_="15550001100"),
        "/test_helpers/messages",
        t.SimulatedEvent,
        {"account_id": "acct_1", "text": "hi", "from": "15550001100"},
    ),
    Case(
        "simulateComment",
        lambda o: o.test_helpers.simulate_comment(account_id="acct_1", text="How much?"),
        "/test_helpers/comments",
        t.SimulatedEvent,
        {"account_id": "acct_1", "text": "How much?"},
    ),
    Case(
        "simulateLead",
        lambda o: o.test_helpers.simulate_lead(account_id="acct_1", fields=[{"name": "email", "values": ["a@b.co"]}]),
        "/test_helpers/leads",
        t.SimulatedEvent,
        {"account_id": "acct_1", "fields": [{"name": "email", "values": ["a@b.co"]}]},
    ),
    Case(
        "simulateMessengerEvent",
        lambda o: o.test_helpers.simulate_messenger_event(account_id="acct_1", type="feedback", from_="1555", score=5),
        "/test_helpers/messenger_events",
        t.SimulatedEvent,
        {"account_id": "acct_1", "type": "feedback", "from": "1555", "score": 5},
    ),
    Case(
        "simulateAccountDisconnect",
        lambda o: o.test_helpers.disconnect_account("acct_1"),
        "/test_helpers/accounts/acct_1/disconnect",
        t.Account,
    ),
    Case(
        "simulateAccountReconnect",
        lambda o: o.test_helpers.reconnect_account("acct_1"),
        "/test_helpers/accounts/acct_1/reconnect",
        t.Account,
    ),
    Case(
        "simulateBillingBalance",
        lambda o: o.test_helpers.simulate_billing_balance(available=0, currency="MNT"),
        "/test_helpers/billing/balance",
        t.BillingBalance,
        {"available": 0, "currency": "MNT"},
    ),
    Case(
        "claimSandbox",
        lambda o: o.sandbox.claim(claim_token="opus_claim_1"),
        "/sandbox/claim",
        t.SandboxClaim,
        {"claim_token": "opus_claim_1"},
    ),
    # Protocols and the connections hub (PR4).
    Case(
        "listProtocols",
        lambda o: o.protocols.list(workspace_id="ws_1"),
        "/protocols",
        t.ProtocolList,
        query={"workspace_id": "ws_1"},
    ),
    Case(
        "updateProtocol",
        lambda o: o.protocols.update("graphql", enabled=True),
        "/protocols/graphql",
        t.Protocol,
        {"enabled": True},
    ),
    Case(
        "listConnections",
        lambda o: o.connections.list(kind="account"),
        "/connections",
        t.Connection,
        query={"kind": "account"},
    ),
    Case(
        "listAnalyticsProtocols",
        lambda o: o.analytics.protocols(granularity="day"),
        "/analytics/protocols",
        t.AnalyticsProtocolBucketList,
        query={"granularity": "day"},
    ),
    # The web chat widget and email (CH1).
    Case(
        "createWidget",
        lambda o: o.widgets.create(name="Shop", allowed_origins=["https://shop.example"]),
        "/widgets",
        t.Widget,
        {"name": "Shop", "allowed_origins": ["https://shop.example"]},
    ),
    Case("listWidgets", lambda o: o.widgets.list(limit=1), "/widgets", t.Widget, query={"limit": "1"}),
    Case("getWidget", lambda o: o.widgets.retrieve("wgt_1"), "/widgets/wgt_1", t.Widget),
    Case(
        "updateWidget",
        lambda o: o.widgets.update("wgt_1", name="Shop 2"),
        "/widgets/wgt_1",
        t.Widget,
        {"name": "Shop 2"},
    ),
    Case("deleteWidget", lambda o: o.widgets.delete("wgt_1"), "/widgets/wgt_1", t.Widget),
    Case(
        "createEmailInbox",
        lambda o: o.email.create_inbox(name="Support", address="support"),
        "/accounts/email",
        t.Account,
        {"name": "Support", "address": "support"},
    ),
    Case(
        "createEmailDomain",
        lambda o: o.email.create_domain(name="bluesky.mn"),
        "/email/domains",
        t.EmailDomain,
        {"name": "bluesky.mn"},
    ),
    Case("listEmailDomains", lambda o: o.email.list_domains(), "/email/domains", t.EmailDomain),
    Case("getEmailDomain", lambda o: o.email.retrieve_domain("edom_1"), "/email/domains/edom_1", t.EmailDomain),
    Case("verifyEmailDomain", lambda o: o.email.verify_domain("edom_1"), "/email/domains/edom_1/verify", t.EmailDomain),
    Case("deleteEmailDomain", lambda o: o.email.delete_domain("edom_1"), "/email/domains/edom_1", t.EmailDomain),
    # The AI gateway (GW1-GW3).
    Case("listAIModels", lambda o: o.ai.list_models(), "/ai/models", t.AIModelList),
    Case(
        "createChatCompletion",
        lambda o: o.ai.create_chat_completion(model="claude-sonnet-5-5", messages=[{"role": "user", "content": "Hi"}]),
        "/ai/chat/completions",
        t.ChatCompletion,
        {"model": "claude-sonnet-5-5", "messages": [{"role": "user", "content": "Hi"}], "stream": False},
    ),
    Case(
        "createEmbeddings",
        lambda o: o.ai.create_embeddings(model="gemini-embedding-2", input="Hi"),
        "/ai/embeddings",
        t.Embeddings,
        {"model": "gemini-embedding-2", "input": "Hi"},
    ),
    Case(
        "createAIProviderKey",
        lambda o: o.ai.provider_keys.create(workspace_id="ws_1", provider="anthropic", api_key="sk-ant-12345678"),
        "/ai/provider_keys",
        t.AIProviderKey,
        {"workspace_id": "ws_1", "provider": "anthropic", "api_key": "sk-ant-12345678"},
    ),
    Case(
        "listAIProviderKeys",
        lambda o: o.ai.provider_keys.list(workspace_id="ws_1"),
        "/ai/provider_keys",
        t.AIProviderKey,
        query={"workspace_id": "ws_1"},
    ),
    Case(
        "getAIProviderKey", lambda o: o.ai.provider_keys.retrieve("aipk_1"), "/ai/provider_keys/aipk_1", t.AIProviderKey
    ),
    Case(
        "updateAIProviderKey",
        lambda o: o.ai.provider_keys.update("aipk_1", status="disabled"),
        "/ai/provider_keys/aipk_1",
        t.AIProviderKey,
        {"status": "disabled"},
    ),
    Case(
        "deleteAIProviderKey",
        lambda o: o.ai.provider_keys.delete("aipk_1"),
        "/ai/provider_keys/aipk_1",
        t.AIProviderKey,
    ),
    Case(
        "listAITokenCaps", lambda o: o.ai.token_caps.list(limit=5), "/ai/token_caps", t.AITokenCap, query={"limit": "5"}
    ),
    Case("getAITokenCap", lambda o: o.ai.token_caps.retrieve("key_1"), "/ai/token_caps/key_1", t.AITokenCap),
    Case(
        "setAITokenCap",
        lambda o: o.ai.token_caps.set("ws_1", daily_tokens=1000, monthly_tokens=None),
        "/ai/token_caps/ws_1",
        t.AITokenCap,
        {"daily_tokens": 1000, "monthly_tokens": None},
    ),
]

# Kept by the generator's tag filter but not part of the client: the document itself, the public waitlist and
# the public sandbox creation (no key; this client always sends one).
NOT_IN_CLIENT = {"getOpenApiDocument", "joinWaitlist", "createSandbox", "getPricing"}


def _reply(case: Case) -> Any:
    item = sample(case.model)
    return json_response(list_body([item]) if OPERATIONS[case.operation].paginated else item)


def _check(case: Case, api: Any, result: Any) -> None:
    op = OPERATIONS[case.operation]
    assert len(api.calls) == 1
    request = api.calls[0]
    assert request.method == op.method
    assert api.path() == "/v1" + case.path
    assert ("idempotency-key" in request.headers) == op.idempotency_key
    if case.body is not None:
        assert api.body() == case.body
    if op.method == "GET" or request.content == b"":
        assert "content-type" not in request.headers
    if case.query is not None:
        assert api.query() == case.query
    if op.paginated:
        assert isinstance(result, (Page, AsyncPage))
        assert [type(item) for item in result.data] == [case.model]
    else:
        assert type(result) is case.model
        assert result.api_response is not None


def test_cases_cover_every_generated_operation_once() -> None:
    covered = [case.operation for case in CASES]
    assert sorted(covered) == sorted(set(OPERATIONS) - NOT_IN_CLIENT)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.operation)
def test_sync_method_maps_to_its_operation(case: Case) -> None:
    api = mock_api(_reply(case))
    _check(case, api, case.call(client(api)))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.operation)
async def test_async_method_maps_to_its_operation(case: Case) -> None:
    api = mock_api(_reply(case))
    _check(case, api, await case.call(async_client(api)))


def test_sync_and_async_clients_have_the_same_namespaces_and_methods() -> None:
    def surface(obj: object, prefix: str = "") -> dict[str, bool]:
        found: dict[str, bool] = {}
        for name in sorted(vars(obj)) + sorted(vars(type(obj))):
            if name.startswith("_"):
                continue
            member = getattr(obj, name)
            if inspect.ismethod(member):
                found[prefix + name.replace("aclose", "close")] = inspect.iscoroutinefunction(member)
            elif type(member).__module__.startswith("opus."):
                found.update(surface(member, f"{prefix}{name}."))
        return found

    sync, asynchronous = surface(Opus("k")), surface(AsyncOpus("k"))
    assert sorted(sync) == sorted(asynchronous)
    assert "meta.whatsapp.templates.create" in sync
    assert "sms.opt_outs.remove" in sync
    assert not any(sync.values())
    plain = {"webhooks.unwrap", "webhooks.verify"}
    assert {name for name, is_async in asynchronous.items() if not is_async} == plain


def test_test_helpers_take_the_sender_as_from_or_as_the_from_key() -> None:
    api = mock_api(json_response(sample(t.SmsKeywordResult)), json_response(sample(t.SimulatedEvent)))
    opus = client(api)
    # The old spelling: it works at run time, but a type checker cannot see the dict as the parameters.
    opus.test_helpers.simulate_inbound_sms(**{"from": "+97699112233", "text": "STOP"})  # type: ignore[arg-type]
    assert api.body() == {"from": "+97699112233", "text": "STOP"}
    opus.test_helpers.simulate_comment(account_id="acct_1", text="How much?", from_="17841400000000001")
    assert api.body(1) == {"account_id": "acct_1", "text": "How much?", "from": "17841400000000001"}


async def test_test_helpers_refuse_two_senders_or_none_before_any_request() -> None:
    api = mock_api()
    with pytest.raises(TypeError, match="not both"):
        client(api).test_helpers.simulate_message(account_id="acct_1", from_="1", **{"from": "2"})  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="not both"):
        await async_client(api).test_helpers.simulate_inbound_sms(from_="+97699112233", text="x", **{"from": "+1"})  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="needs the sender"):
        client(api).test_helpers.simulate_inbound_sms(text="STOP")
    assert api.calls == []


def test_inbound_sms_kwargs_are_the_generated_params_with_from_optional() -> None:
    from opus._sync.resources.test_mode import SimulateInboundSmsKwargs

    generated = t.SimulateInboundSmsParams
    assert set(SimulateInboundSmsKwargs.__annotations__) == set(generated.__annotations__)
    assert SimulateInboundSmsKwargs.__required_keys__ == generated.__required_keys__ - {"from"}


def test_rotate_secret_without_parameters_sends_an_empty_object() -> None:
    api = mock_api(json_response(sample(t.CreatedWebhookEndpoint)))
    client(api).webhooks.endpoints.rotate_secret("we_1")
    assert api.body() == {}
    assert "idempotency-key" not in api.calls[0].headers


def test_create_key_from_a_preset_sends_the_preset_and_only_the_fields_given() -> None:
    api = mock_api(json_response(sample(t.CreatedApiKey)))
    client(api).api_keys.create(preset="responder", account_ids=["acct_1"])
    assert api.body() == {"preset": "responder", "account_ids": ["acct_1"]}


def test_request_series_by_error_code_and_summary_of_one_key_send_their_parameters() -> None:
    api = mock_api(json_response(sample(t.AnalyticsRequestBucketList)), json_response(sample(t.AnalyticsSummary)))
    opus = client(api)
    opus.analytics.requests(group_by="error_code")
    opus.analytics.summary(api_key_id="key_1")
    assert [str(call.url.query, "ascii") for call in api.calls] == ["group_by=error_code", "api_key_id=key_1"]


@pytest.mark.parametrize("segment", [".", "..", "..."])
def test_dot_segment_path_parameter_is_rejected_before_any_request(segment: str) -> None:
    # An HTTP client resolves `/events/..` to `/`, which would reach another operation with the caller's key.
    api = mock_api(json_response({}))
    opus = client(api)
    with pytest.raises(ValueError, match="dot segment"):
        opus.events.retrieve(segment)
    with pytest.raises(ValueError, match="dot segment"):
        opus.webhooks.endpoints.rotate_secret(segment)
    with pytest.raises(ValueError, match="dot segment"):
        opus.meta.threads.hide_reply("acct_1", segment)
    with pytest.raises(ValueError, match="non-empty"):
        opus.events.retrieve("")
    assert len(api.calls) == 0


def test_path_parameter_with_dots_inside_is_sent_encoded() -> None:
    api = mock_api(json_response(sample(t.TestPingEvent)))
    client(api).events.retrieve("evt.1/../x")
    assert api.path() == "/v1/events/evt.1%2F..%2Fx"


def test_missing_account_maps_to_not_found() -> None:
    api = mock_api(problem(404, "not_found", {"error_type": "not_found"}))
    with pytest.raises(NotFoundError):
        client(api).accounts.retrieve("acct_missing")


def test_connect_telegram_is_not_repeated_after_a_5xx() -> None:
    api = mock_api(problem(500, "internal_error"))
    with pytest.raises(InternalServerError):
        client(api).accounts.connect_telegram(workspace_id="ws_1", bot_token="123:abc")
    assert len(api.calls) == 1


def test_closed_window_maps_to_unprocessable_entity_with_details() -> None:
    api = mock_api(problem(422, "outside_window", {"details": {"allowed": ["template"]}}))
    with pytest.raises(UnprocessableEntityError) as caught:
        client(api).messages.send("conv_1", text="Hello")
    assert caught.value.details == {"allowed": ["template"]}


def test_daily_post_cap_maps_to_rate_limit_and_inactive_account_to_conflict() -> None:
    api = mock_api(problem(429, "daily_cap_exceeded", {"retry_after": 20_000}))
    with pytest.raises(RateLimitError) as caught:
        client(api).posts.create(account_ids=["acct_1"], text="x")
    assert caught.value.retry_after == 20_000
    api = mock_api(problem(409, "account_not_active"))
    with pytest.raises(ConflictError):
        client(api).posts.create(account_ids=["acct_1"], text="x")


def test_missing_ads_permission_maps_to_permission_denied() -> None:
    api = mock_api(problem(403, "insufficient_scope", {"details": {"required_scope": "ads:read"}}))
    with pytest.raises(PermissionDeniedError):
        client(api).meta.ads.campaigns.list("acct_1")


def test_platform_list_pages_with_the_platform_cursor_on_the_same_path() -> None:
    cursor = "QVFIUjB4_platform.cursor%3D"
    api = mock_api(
        json_response(list_body([sample(t.LeadForm, provider_id="f1")], cursor)),
        json_response(list_body([sample(t.LeadForm, provider_id="f2")])),
    )
    ids = [form.provider_id for form in client(api).meta.leads.forms.list("acct_1", limit=1)]
    assert ids == ["f1", "f2"]
    assert api.path(1) == "/v1/accounts/acct_1/lead-forms"
    assert api.query(1) == {"limit": "1", "cursor": cursor}
