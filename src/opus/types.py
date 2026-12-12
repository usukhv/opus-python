"""Names for the generated models and parameters of the resources this SDK covers.

Models (what the API answers) are pydantic models; `...Params` are TypedDicts of the keyword arguments a method
takes. Members are snake_case, as on the wire. The names match the TypeScript SDK's.
"""

from __future__ import annotations

from typing_extensions import TypedDict

from ._base import RequestOptions
from ._events import Event, UnknownEvent
from ._generated import events as _events
from ._generated import params as _p

# One model per event type (`MessageReceivedEvent`, ...), with `KnownEvent` and `EVENT_MODELS`.
from ._generated.events import *  # noqa: F403
from ._generated.models import (
    Account,
    AccountLink,
    AdInsightList,
    AdObject,
    AgentApprovalStats,
    AgentCall,
    AgentControls,
    AgentEval,
    AgentEvalRun,
    AgentIdentity,
    AgentMemory,
    AgentRun,
    AgentSchedule,
    AgentSuggestion,
    AIModel,
    AIModelList,
    AIProviderKey,
    AITokenCap,
    AnalyticsAutomationBucket,
    AnalyticsAutomationBucketList,
    AnalyticsBroadcastBucket,
    AnalyticsBroadcastBucketList,
    AnalyticsMessageBucket,
    AnalyticsMessageBucketList,
    AnalyticsOutcomeBucket,
    AnalyticsOutcomeBucketList,
    AnalyticsProtocolBucket,
    AnalyticsProtocolBucketList,
    AnalyticsRequestBucket,
    AnalyticsRequestBucketList,
    AnalyticsSummary,
    AnalyticsWebhookEndpointTotals,
    AnalyticsWebhookEndpointTotalsList,
    ApiKey,
    ApiKeyPreset,
    ApiKeyPresetList,
    Approval,
    AuditEntry,
    Automation,
    AutomationAction,
    AutomationActionResult,
    AutomationMatch,
    AutomationRun,
    AutomationSettings,
    AutomationStats,
    AutomationTest,
    AutomationVersion,
    BillingBalance,
    BillingPayment,
    BillingPlan,
    BillingSubscription,
    BillingUsage,
    BillingUsageList,
    BillingWorkspaceSpendLimit,
    Broadcast,
    BroadcastDryRun,
    BroadcastRecipient,
    ChatCompletion,
    Comment,
    Connection,
    ConnectSession,
    Contact,
    ContactBulkTag,
    ContactField,
    ContactIdentity,
    ContactImport,
    ContactNote,
    ContactSubscription,
    ContactSubscriptionList,
    Conversation,
    ConversationContext,
    ConversationHandoff,
    ConversationHandoffResult,
    ConversationOutcome,
    ConversationOutcomeResult,
    ConversionEvent,
    CreatedApiKey,
    CreatedConnectSession,
    CreatedWebhookEndpoint,
    DeletedContact,
    DigestSubscription,
    EbarimtMerchant,
    EbarimtMerchantVerification,
    EbarimtReceipt,
    EbarimtTaxpayer,
    EmailDomain,
    Embeddings,
    Form,
    FormAnswer,
    FormQuestion,
    FormResponse,
    FormSession,
    FormTestResult,
    FormVersion,
    HostedAgent,
    KnowledgeBase,
    KnowledgeDocument,
    KnowledgeSearchHit,
    KnowledgeSearchResult,
    LastError,
    Lead,
    LeadForm,
    LeadFormSettings,
    LoggedRequest,
    Me,
    Message,
    MessageButton,
    MessageInteractive,
    MessagingProfile,
    MessengerLibraryTemplate,
    MessengerTemplate,
    MetricList,
    NotificationRoute,
    Organization,
    PlatformLead,
    PlatformPost,
    Post,
    PostGroup,
    Protocol,
    ProtocolList,
    QuickReply,
    ReplyToken,
    Sandbox,
    SandboxClaim,
    Segment,
    SimulatedEvent,
    SmsEstimate,
    SmsKeywordResult,
    SmsMessage,
    SmsOptOut,
    SmsOtp,
    SmsSenderList,
    Task,
    TaskActivity,
    TaskChange,
    TaskComment,
    TaskSource,
    TaskState,
    TaskStateList,
    TeamAttachment,
    TeamChannel,
    TeamChannelMember,
    TeamChannelMemberList,
    TeamMember,
    TeamMemberList,
    TeamMention,
    TeamMessage,
    TeamReaction,
    TeamReactionSummary,
    TeamRef,
    ThreadsReply,
    ThreadsReplyJob,
    ThreadsReplyVisibility,
    TodayUsage,
    UsageTotal,
    UsageTotalList,
    WebhookDelivery,
    WebhookEndpoint,
    WebhookEndpointStats,
    WelcomeMessageFlow,
    WelcomeMessageFlowDeleted,
    WelcomeMessageFlowList,
    WhatsAppConversationStart,
    WhatsAppPhone,
    WhatsAppTemplate,
    Widget,
    Workspace,
    WorkspaceOutcomeRules,
)
from ._response import APIResponse, RateLimit

ApiKeyCreateParams = _p.CreateApiKeyParams
ApiKeyListParams = _p.ListApiKeysQuery

WorkspaceCreateParams = _p.CreateWorkspaceParams
WorkspaceListParams = _p.ListWorkspacesQuery
WorkspaceUpdateParams = _p.UpdateWorkspaceParams

WebhookEndpointCreateParams = _p.CreateWebhookEndpointParams
WebhookEndpointListParams = _p.ListWebhookEndpointsQuery
WebhookDeliveryListParams = _p.ListWebhookDeliveriesQuery
WebhookEndpointUpdateParams = _p.UpdateWebhookEndpointParams
WebhookSecretRotateParams = _p.RotateWebhookSecretParams
WebhookEndpointStatsParams = _p.GetWebhookEndpointStatsQuery

EventListParams = _p.ListEventsQuery

AnalyticsSummaryParams = _p.GetAnalyticsSummaryQuery
AnalyticsRequestsParams = _p.ListAnalyticsRequestsQuery
AnalyticsMessagesParams = _p.ListAnalyticsMessagesQuery
AnalyticsWebhooksParams = _p.ListAnalyticsWebhooksQuery
AnalyticsAutomationsParams = _p.ListAnalyticsAutomationsQuery
AnalyticsBroadcastsParams = _p.ListAnalyticsBroadcastsQuery
AnalyticsOutcomesParams = _p.ListAnalyticsOutcomesQuery
AnalyticsProtocolsParams = _p.ListAnalyticsProtocolsQuery
ProtocolListParams = _p.ListProtocolsQuery
ProtocolUpdateParams = _p.UpdateProtocolParams
ConnectionListParams = _p.ListConnectionsQuery
WidgetCreateParams = _p.CreateWidgetParams
WidgetUpdateParams = _p.UpdateWidgetParams
WidgetListParams = _p.ListWidgetsQuery
EmailDomainCreateParams = _p.CreateEmailDomainParams
EmailDomainListParams = _p.ListEmailDomainsQuery
EmailInboxCreateParams = _p.CreateEmailInboxParams

AuditListParams = _p.ListAuditEntriesQuery
RequestListParams = _p.ListRequestsQuery
UsageParams = _p.GetUsageQuery
BillingUsageParams = _p.ListBillingUsageQuery
BillingPaymentListParams = _p.ListBillingPaymentsQuery
BillingSpendLimitParams = _p.SetBillingSpendLimitParams
SimulateBillingBalanceParams = _p.SimulateBillingBalanceParams
EbarimtMerchantCreateParams = _p.CreateEbarimtMerchantParams
EbarimtMerchantListParams = _p.ListEbarimtMerchantsQuery
ChatCompletionCreateParams = _p.CreateChatCompletionParams
EmbeddingCreateParams = _p.CreateEmbeddingsParams
AIProviderKeyCreateParams = _p.CreateAIProviderKeyParams
AIProviderKeyUpdateParams = _p.UpdateAIProviderKeyParams
AIProviderKeyListParams = _p.ListAIProviderKeysQuery
AITokenCapListParams = _p.ListAITokenCapsQuery
AITokenCapSetParams = _p.SetAITokenCapParams
EbarimtMerchantVerificationCreateParams = _p.CreateEbarimtMerchantVerificationParams
EbarimtReceiptIssueParams = _p.CreateEbarimtReceiptParams
EbarimtReceiptListParams = _p.ListEbarimtReceiptsQuery
EbarimtReceiptItem = _p.EbarimtReceiptItem

AccountListParams = _p.ListAccountsQuery
AccountLinkParams = _p.GetAccountLinkQuery
AccountUpdateParams = _p.UpdateAccountParams
TelegramBotConnectParams = _p.ConnectTelegramBotParams
DiscordBotConnectParams = _p.ConnectDiscordBotParams
SlackAppConnectParams = _p.ConnectSlackAppParams
LineChannelConnectParams = _p.ConnectLineChannelParams
ViberBotConnectParams = _p.ConnectViberBotParams
TeamsBotConnectParams = _p.ConnectTeamsBotParams
MessagingProfileUpdateParams = _p.PutMessagingProfileParams
ConnectSessionCreateParams = _p.CreateConnectSessionParams

ConversationListParams = _p.ListConversationsQuery
ConversationUpdateParams = _p.UpdateConversationParams
MessageListParams = _p.ListMessagesQuery


class MessageSendParams(_p.SendMessageParams, _p.SendMessageQuery):
    """The message to send, with the server-side `wait` (seconds, 0 to 30) of the operation's query."""


class MessageCreateParams(_p.CreateMessageParams, _p.CreateMessageQuery):
    """A message to a conversation or to a person on a channel, with `wait` and `include` of the query."""


ConversationContextParams = _p.GetConversationContextQuery
ContactListParams = _p.ListContactsQuery
ContactUpdateParams = _p.UpdateContactParams
ContactAddTagsParams = _p.AddContactTagsParams
ContactBulkTagParams = _p.BulkTagContactsParams
ContactSubscriptionsSetParams = _p.SetContactSubscriptionsParams
ContactNoteCreateParams = _p.CreateContactNoteParams
ContactNoteListParams = _p.ListContactNotesQuery
ContactFieldCreateParams = _p.CreateContactFieldParams
ContactFieldUpdateParams = _p.UpdateContactFieldParams
ContactFieldListParams = _p.ListContactFieldsQuery
ContactImportCreateParams = _p.CreateContactImportParams
SegmentCreateParams = _p.CreateSegmentParams
SegmentUpdateParams = _p.UpdateSegmentParams
SegmentListParams = _p.ListSegmentsQuery
SegmentContactListParams = _p.ListSegmentContactsQuery
SimulateInboundSmsParams = _p.SimulateInboundSmsParams

AutomationCreateParams = _p.CreateAutomationParams
AutomationUpdateParams = _p.UpdateAutomationParams
AutomationListParams = _p.ListAutomationsQuery
AutomationRunListParams = _p.ListAutomationRunsQuery
AutomationStatsParams = _p.GetAutomationStatsQuery
AutomationVersionListParams = _p.ListAutomationVersionsQuery
# `event_id` or `sample`, one of them.
AutomationTestParams = _p.TestAutomationParams
# The whole settings to set; a member left out goes back to its default.
AutomationSettingsUpdateParams = _p.PutAutomationSettingsParams
# An action and a match as a request takes them (`AutomationAction` and `AutomationMatch` are the answered models).
AutomationActionParams = _p.AutomationAction
AutomationMatchParams = _p.AutomationMatchInput
AutomationLimitsParams = _p.AutomationLimits

# The body of a broadcast and of its dry run.
BroadcastCreateParams = _p.CreateBroadcastParams
BroadcastListParams = _p.ListBroadcastsQuery
BroadcastRecipientListParams = _p.ListBroadcastRecipientsQuery

# Approvals (A1): the filters and the bodies of a decision.
ApprovalListParams = _p.ListApprovalsQuery
ApprovalApproveParams = _p.ApproveApprovalParams
ApprovalRejectParams = _p.RejectApprovalParams

# Notification routes (A4): Slack and Teams channels for approval and handoff cards.
NotificationRouteCreateParams = _p.CreateNotificationRouteParams
NotificationRouteUpdateParams = _p.UpdateNotificationRouteParams
NotificationRouteListParams = _p.ListNotificationRoutesQuery

# Team chat (A5 T1): members, channels, messages and mentions.
TeamMemberListParams = _p.ListTeamMembersQuery
TeamChannelCreateParams = _p.CreateTeamChannelParams
TeamChannelUpdateParams = _p.UpdateTeamChannelParams
TeamChannelListParams = _p.ListTeamChannelsQuery
TeamChannelMemberAddParams = _p.AddTeamChannelMemberParams
TeamMessageCreateParams = _p.PostTeamMessageParams
TeamMessageUpdateParams = _p.EditTeamMessageParams
TeamCardChooseParams = _p.ChooseTeamCardParams
TeamMessageListParams = _p.ListTeamMessagesQuery
TeamReplyListParams = _p.ListTeamRepliesQuery
TeamMentionListParams = _p.ListTeamMentionsQuery
TeamAttachmentParams = _p.TeamAttachment
TeamReactionAddParams = _p.AddTeamReactionParams
TeamChannelReadParams = _p.MarkTeamChannelReadParams

# Daily digests (A5 T5): a person's subscription per workspace.
DigestSubscriptionCreateParams = _p.CreateDigestSubscriptionParams
DigestSubscriptionUpdateParams = _p.UpdateDigestSubscriptionParams
DigestSubscriptionListParams = _p.ListDigestSubscriptionsQuery

# Task board (A5 T3): tasks, comments, history and the board's states.
TaskCreateParams = _p.CreateTaskParams
TaskUpdateParams = _p.UpdateTaskParams
TaskMergeParams = _p.MergeTaskParams
TaskListParams = _p.ListTasksQuery
TaskSourceParams = _p.TaskSourceInput
TaskCommentCreateParams = _p.AddTaskCommentParams
TaskCommentListParams = _p.ListTaskCommentsQuery
TaskActivityListParams = _p.ListTaskActivityQuery
TaskStateCreateParams = _p.CreateTaskStateParams
TaskStateUpdateParams = _p.UpdateTaskStateParams
TaskStateListParams = _p.ListTaskStatesQuery

# Chat forms (F1): the bodies and filters.
FormCreateParams = _p.CreateFormParams
FormUpdateParams = _p.UpdateFormParams
FormListParams = _p.ListFormsQuery
FormVersionListParams = _p.ListFormVersionsQuery
FormTestParams = _p.TestFormParams
FormSessionStartParams = _p.StartFormSessionParams
FormResponseListParams = _p.ListFormResponsesQuery

# Knowledge bases (KB1-KB2): the bodies and filters.
KnowledgeBaseCreateParams = _p.CreateKnowledgeBaseParams
KnowledgeBaseUpdateParams = _p.UpdateKnowledgeBaseParams
KnowledgeBaseListParams = _p.ListKnowledgeBasesQuery
KnowledgeDocumentCreateParams = _p.CreateKnowledgeDocumentParams
KnowledgeDocumentListParams = _p.ListKnowledgeDocumentsQuery
KnowledgeSearchParams = _p.KnowledgeSearchParams
# Hosted agents (AG1, AG3): the bodies and filters.
HostedAgentCreateParams = _p.CreateHostedAgentParams
HostedAgentUpdateParams = _p.UpdateHostedAgentParams
HostedAgentEmployParams = _p.EmployHostedAgentParams
HostedAgentListParams = _p.ListHostedAgentsQuery
AgentRunListParams = _p.ListHostedAgentRunsQuery
AgentApprovalStatsParams = _p.GetHostedAgentApprovalStatsQuery
AgentEvalCreateParams = _p.CreateAgentEvalParams
AgentEvalListParams = _p.ListAgentEvalsQuery
AgentEvalRunListParams = _p.ListAgentEvalRunsQuery

# Hosted agent schedules and suggestions (A3).
AgentScheduleCreateParams = _p.CreateAgentScheduleParams
AgentScheduleUpdateParams = _p.UpdateAgentScheduleParams
AgentScheduleTargetParams = _p.AgentScheduleTargetParams
AgentScheduleListParams = _p.ListAgentSchedulesQuery
AgentSuggestionListParams = _p.ListAgentSuggestionsQuery

# Agent memory (A5 T5): proposals for review, then active and pinned memories.
AgentMemoryCreateParams = _p.CreateAgentMemoryParams
AgentMemoryUpdateParams = _p.UpdateAgentMemoryParams
AgentMemoryDecideParams = _p.DecideAgentMemoryParams
AgentMemoryListParams = _p.ListAgentMemoriesQuery


class AgentSuggestionAcceptParams(TypedDict, total=False):
    """The body of `ai.agent_suggestions.accept()`: declared inline by the API, so not generated."""

    eval_id: str
    """For an `eval_case`: the eval set (`agteval_...`) of the agent to add it to."""


# The agent channel (AC1, PR3): identities and calls.
AgentIdentityCreateParams = _p.CreateAgentIdentityParams
AgentIdentityUpdateParams = _p.UpdateAgentIdentityParams
AgentIdentityListParams = _p.ListAgentIdentitiesQuery
AgentCallCreateParams = _p.CreateAgentCallParams

HandoffParams = _p.HandoffParams
ResumeConversationParams = _p.ResumeConversationParams
ResolveConversationParams = _p.ResolveConversationParams
MessageRejectParams = _p.RejectMessageParams
ReplyTokenCreateParams = _p.CreateReplyTokenParams
AgentsPauseParams = _p.PauseAgentsParams


class MessageApproveParams(_p.ApproveMessageParams, _p.ApproveMessageQuery):
    """A person's approval of a draft, with the server-side `wait` (seconds, 0 to 30) of the operation's query."""


PostCreateParams = _p.CreatePostParams
PostUpdateParams = _p.UpdatePostParams
PostListParams = _p.ListPostsQuery

CommentListParams = _p.ListCommentsQuery
CommentTextParams = _p.TextRequest

SmsSendParams = _p.SendSmsParams
SmsMessageListParams = _p.ListSmsMessagesQuery
SmsEstimateParams = _p.EstimateSmsParams
SmsOptOutAddParams = _p.AddSmsOptOutParams
SmsOptOutListParams = _p.ListSmsOptOutsQuery
SmsOtpSendParams = _p.SendSmsOtpParams
SmsOtpVerifyParams = _p.VerifySmsOtpParams

LeadListParams = _p.ListLeadsQuery
LeadFormCreateParams = _p.CreateLeadFormParams
LeadFormListParams = _p.ListLeadFormsQuery
LeadFormLeadListParams = _p.ListLeadFormLeadsQuery
LeadFormSettingsPutParams = _p.PutLeadFormSettingsParams
ConversionEventSendParams = _p.SendConversionEventParams

AdCampaignListParams = _p.ListAdCampaignsQuery
AdSetListParams = _p.ListAdSetsQuery
AdListParams = _p.ListAdsQuery
AdCampaignCreateParams = _p.CreateAdCampaignParams
AdSetCreateParams = _p.CreateAdSetParams
AdCreateParams = _p.CreateAdParams
AdObjectUpdateParams = _p.UpdateAdObjectParams
AdInsightParams = _p.GetAdInsightsQuery
WelcomeMessageFlowCreateParams = _p.CreateWelcomeMessageFlowParams

AccountInsightParams = _p.GetAccountInsightsQuery
PostInsightParams = _p.GetPostInsightsQuery
PlatformPostInsightParams = _p.GetPlatformPostInsightsQuery
PlatformPostListParams = _p.ListPlatformPostsQuery

SimulateMessageParams = _p.SimulateMessageParams
SimulateFormAnswerParams = _p.SimulateFormAnswerParams
SimulateCommentParams = _p.SimulateCommentParams
SimulateLeadParams = _p.SimulateLeadParams
SimulateMessengerEventParams = _p.SimulateMessengerEventParams
SandboxClaimParams = _p.ClaimSandboxParams

ThreadsReplyListParams = _p.ListThreadsRepliesQuery
ThreadsMentionListParams = _p.ListThreadsMentionsQuery
ThreadsReplyCreateParams = _p.CreateThreadsReplyParams

WhatsAppTemplateCreateParams = _p.CreateWhatsAppTemplateParams
WhatsAppTemplateListParams = _p.ListWhatsAppTemplatesQuery
WhatsAppConversationStartParams = _p.StartWhatsAppConversationParams

MessengerTemplateCreateParams = _p.CreateMessengerTemplateParams
MessengerTemplateListParams = _p.ListMessengerTemplatesQuery
MessengerTemplateLibraryListParams = _p.ListMessengerTemplateLibraryQuery

__all__ = [
    "AIModel",
    "AIModelList",
    "AIProviderKey",
    "AIProviderKeyCreateParams",
    "AIProviderKeyListParams",
    "AIProviderKeyUpdateParams",
    "AITokenCap",
    "AITokenCapListParams",
    "AITokenCapSetParams",
    "APIResponse",
    "Account",
    "AccountInsightParams",
    "AccountLink",
    "AccountLinkParams",
    "AccountListParams",
    "AccountUpdateParams",
    "AdCampaignCreateParams",
    "AdCampaignListParams",
    "AdCreateParams",
    "AdInsightList",
    "AdInsightParams",
    "AdListParams",
    "AdObject",
    "AdObjectUpdateParams",
    "AdSetCreateParams",
    "AdSetListParams",
    "AgentApprovalStats",
    "AgentApprovalStatsParams",
    "AgentCall",
    "AgentCallCreateParams",
    "AgentControls",
    "AgentEval",
    "AgentEvalCreateParams",
    "AgentEvalListParams",
    "AgentEvalRun",
    "AgentEvalRunListParams",
    "AgentIdentity",
    "AgentIdentityCreateParams",
    "AgentIdentityListParams",
    "AgentIdentityUpdateParams",
    "AgentMemory",
    "AgentMemoryCreateParams",
    "AgentMemoryDecideParams",
    "AgentMemoryListParams",
    "AgentMemoryUpdateParams",
    "AgentRun",
    "AgentRunListParams",
    "AgentSchedule",
    "AgentScheduleCreateParams",
    "AgentScheduleListParams",
    "AgentScheduleTargetParams",
    "AgentScheduleUpdateParams",
    "AgentSuggestion",
    "AgentSuggestionAcceptParams",
    "AgentSuggestionListParams",
    "AgentsPauseParams",
    "AnalyticsAutomationBucket",
    "AnalyticsAutomationBucketList",
    "AnalyticsAutomationsParams",
    "AnalyticsBroadcastBucket",
    "AnalyticsBroadcastBucketList",
    "AnalyticsBroadcastsParams",
    "AnalyticsMessageBucket",
    "AnalyticsMessageBucketList",
    "AnalyticsMessagesParams",
    "AnalyticsOutcomeBucket",
    "AnalyticsOutcomeBucketList",
    "AnalyticsOutcomesParams",
    "AnalyticsProtocolBucket",
    "AnalyticsProtocolBucketList",
    "AnalyticsProtocolsParams",
    "AnalyticsRequestBucket",
    "AnalyticsRequestBucketList",
    "AnalyticsRequestsParams",
    "AnalyticsSummary",
    "AnalyticsSummaryParams",
    "AnalyticsWebhookEndpointTotals",
    "AnalyticsWebhookEndpointTotalsList",
    "AnalyticsWebhooksParams",
    "ApiKey",
    "ApiKeyCreateParams",
    "ApiKeyListParams",
    "ApiKeyPreset",
    "ApiKeyPresetList",
    "Approval",
    "ApprovalApproveParams",
    "ApprovalListParams",
    "ApprovalRejectParams",
    "AuditEntry",
    "AuditListParams",
    "Automation",
    "AutomationAction",
    "AutomationActionParams",
    "AutomationActionResult",
    "AutomationCreateParams",
    "AutomationLimitsParams",
    "AutomationListParams",
    "AutomationMatch",
    "AutomationMatchParams",
    "AutomationRun",
    "AutomationRunListParams",
    "AutomationSettings",
    "AutomationSettingsUpdateParams",
    "AutomationStats",
    "AutomationStatsParams",
    "AutomationTest",
    "AutomationTestParams",
    "AutomationUpdateParams",
    "AutomationVersion",
    "AutomationVersionListParams",
    "BillingBalance",
    "BillingPayment",
    "BillingPaymentListParams",
    "BillingPlan",
    "BillingSpendLimitParams",
    "BillingSubscription",
    "BillingUsage",
    "BillingUsageList",
    "BillingUsageParams",
    "BillingWorkspaceSpendLimit",
    "Broadcast",
    "BroadcastCreateParams",
    "BroadcastDryRun",
    "BroadcastListParams",
    "BroadcastRecipient",
    "BroadcastRecipientListParams",
    "ChatCompletion",
    "ChatCompletionCreateParams",
    "Comment",
    "CommentListParams",
    "CommentTextParams",
    "ConnectSession",
    "ConnectSessionCreateParams",
    "Connection",
    "ConnectionListParams",
    "Contact",
    "ContactAddTagsParams",
    "ContactBulkTag",
    "ContactBulkTagParams",
    "ContactField",
    "ContactFieldCreateParams",
    "ContactFieldListParams",
    "ContactFieldUpdateParams",
    "ContactIdentity",
    "ContactImport",
    "ContactImportCreateParams",
    "ContactListParams",
    "ContactNote",
    "ContactNoteCreateParams",
    "ContactNoteListParams",
    "ContactSubscription",
    "ContactSubscriptionList",
    "ContactSubscriptionsSetParams",
    "ContactUpdateParams",
    "Conversation",
    "ConversationContext",
    "ConversationContextParams",
    "ConversationHandoff",
    "ConversationHandoffResult",
    "ConversationListParams",
    "ConversationOutcome",
    "ConversationOutcomeResult",
    "ConversationUpdateParams",
    "ConversionEvent",
    "ConversionEventSendParams",
    "CreatedApiKey",
    "CreatedConnectSession",
    "CreatedWebhookEndpoint",
    "DeletedContact",
    "DigestSubscription",
    "DigestSubscriptionCreateParams",
    "DigestSubscriptionListParams",
    "DigestSubscriptionUpdateParams",
    "DiscordBotConnectParams",
    "EbarimtMerchant",
    "EbarimtMerchantCreateParams",
    "EbarimtMerchantListParams",
    "EbarimtMerchantVerification",
    "EbarimtMerchantVerificationCreateParams",
    "EbarimtReceipt",
    "EbarimtReceiptIssueParams",
    "EbarimtReceiptItem",
    "EbarimtReceiptListParams",
    "EbarimtTaxpayer",
    "EmailDomain",
    "EmailDomainCreateParams",
    "EmailDomainListParams",
    "EmailInboxCreateParams",
    "EmbeddingCreateParams",
    "Embeddings",
    "Event",
    "EventListParams",
    "Form",
    "FormAnswer",
    "FormCreateParams",
    "FormListParams",
    "FormQuestion",
    "FormResponse",
    "FormResponseListParams",
    "FormSession",
    "FormSessionStartParams",
    "FormTestParams",
    "FormTestResult",
    "FormUpdateParams",
    "FormVersion",
    "FormVersionListParams",
    "HandoffParams",
    "HostedAgent",
    "HostedAgentCreateParams",
    "HostedAgentEmployParams",
    "HostedAgentListParams",
    "HostedAgentUpdateParams",
    "KnowledgeBase",
    "KnowledgeBaseCreateParams",
    "KnowledgeBaseListParams",
    "KnowledgeBaseUpdateParams",
    "KnowledgeDocument",
    "KnowledgeDocumentCreateParams",
    "KnowledgeDocumentListParams",
    "KnowledgeSearchHit",
    "KnowledgeSearchParams",
    "KnowledgeSearchResult",
    "LastError",
    "Lead",
    "LeadForm",
    "LeadFormCreateParams",
    "LeadFormLeadListParams",
    "LeadFormListParams",
    "LeadFormSettings",
    "LeadFormSettingsPutParams",
    "LeadListParams",
    "LineChannelConnectParams",
    "LoggedRequest",
    "Me",
    "Message",
    "MessageApproveParams",
    "MessageButton",
    "MessageCreateParams",
    "MessageInteractive",
    "MessageListParams",
    "MessageRejectParams",
    "MessageSendParams",
    "MessagingProfile",
    "MessagingProfileUpdateParams",
    "MessengerLibraryTemplate",
    "MessengerTemplate",
    "MessengerTemplateCreateParams",
    "MessengerTemplateLibraryListParams",
    "MessengerTemplateListParams",
    "MetricList",
    "NotificationRoute",
    "NotificationRouteCreateParams",
    "NotificationRouteListParams",
    "NotificationRouteUpdateParams",
    "Organization",
    "PlatformLead",
    "PlatformPost",
    "PlatformPostInsightParams",
    "PlatformPostListParams",
    "Post",
    "PostCreateParams",
    "PostGroup",
    "PostInsightParams",
    "PostListParams",
    "PostUpdateParams",
    "Protocol",
    "ProtocolList",
    "ProtocolListParams",
    "ProtocolUpdateParams",
    "QuickReply",
    "RateLimit",
    "ReplyToken",
    "ReplyTokenCreateParams",
    "RequestListParams",
    "RequestOptions",
    "ResolveConversationParams",
    "ResumeConversationParams",
    "Sandbox",
    "SandboxClaim",
    "SandboxClaimParams",
    "Segment",
    "SegmentContactListParams",
    "SegmentCreateParams",
    "SegmentListParams",
    "SegmentUpdateParams",
    "SimulateBillingBalanceParams",
    "SimulateCommentParams",
    "SimulateFormAnswerParams",
    "SimulateInboundSmsParams",
    "SimulateLeadParams",
    "SimulateMessageParams",
    "SimulateMessengerEventParams",
    "SimulatedEvent",
    "SlackAppConnectParams",
    "SmsEstimate",
    "SmsEstimateParams",
    "SmsKeywordResult",
    "SmsMessage",
    "SmsMessageListParams",
    "SmsOptOut",
    "SmsOptOutAddParams",
    "SmsOptOutListParams",
    "SmsOtp",
    "SmsOtpSendParams",
    "SmsOtpVerifyParams",
    "SmsSendParams",
    "SmsSenderList",
    "Task",
    "TaskActivity",
    "TaskActivityListParams",
    "TaskChange",
    "TaskComment",
    "TaskCommentCreateParams",
    "TaskCommentListParams",
    "TaskCreateParams",
    "TaskListParams",
    "TaskMergeParams",
    "TaskSource",
    "TaskSourceParams",
    "TaskState",
    "TaskStateCreateParams",
    "TaskStateList",
    "TaskStateListParams",
    "TaskStateUpdateParams",
    "TaskUpdateParams",
    "TeamAttachment",
    "TeamAttachmentParams",
    "TeamCardChooseParams",
    "TeamChannel",
    "TeamChannelCreateParams",
    "TeamChannelListParams",
    "TeamChannelMember",
    "TeamChannelMemberAddParams",
    "TeamChannelMemberList",
    "TeamChannelReadParams",
    "TeamChannelUpdateParams",
    "TeamMember",
    "TeamMemberList",
    "TeamMemberListParams",
    "TeamMention",
    "TeamMentionListParams",
    "TeamMessage",
    "TeamMessageCreateParams",
    "TeamMessageListParams",
    "TeamMessageUpdateParams",
    "TeamReaction",
    "TeamReactionAddParams",
    "TeamReactionSummary",
    "TeamRef",
    "TeamReplyListParams",
    "TeamsBotConnectParams",
    "TelegramBotConnectParams",
    "ThreadsMentionListParams",
    "ThreadsReply",
    "ThreadsReplyCreateParams",
    "ThreadsReplyJob",
    "ThreadsReplyListParams",
    "ThreadsReplyVisibility",
    "TodayUsage",
    "UnknownEvent",
    "UsageParams",
    "UsageTotal",
    "UsageTotalList",
    "ViberBotConnectParams",
    "WebhookDelivery",
    "WebhookDeliveryListParams",
    "WebhookEndpoint",
    "WebhookEndpointCreateParams",
    "WebhookEndpointListParams",
    "WebhookEndpointStats",
    "WebhookEndpointStatsParams",
    "WebhookEndpointUpdateParams",
    "WebhookSecretRotateParams",
    "WelcomeMessageFlow",
    "WelcomeMessageFlowCreateParams",
    "WelcomeMessageFlowDeleted",
    "WelcomeMessageFlowList",
    "WhatsAppConversationStart",
    "WhatsAppConversationStartParams",
    "WhatsAppPhone",
    "WhatsAppTemplate",
    "WhatsAppTemplateCreateParams",
    "WhatsAppTemplateListParams",
    "Widget",
    "WidgetCreateParams",
    "WidgetListParams",
    "WidgetUpdateParams",
    "Workspace",
    "WorkspaceCreateParams",
    "WorkspaceListParams",
    "WorkspaceOutcomeRules",
    "WorkspaceUpdateParams",
]
__all__ += _events.__all__
