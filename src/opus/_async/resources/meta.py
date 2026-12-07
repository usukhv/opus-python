"""Meta platform resources of a connected account: leads, ads, insights, Threads, WhatsApp, Messenger templates
and conversions.

Their lists page with the platform's own cursor; the SDK treats it like any other `next_cursor`.
"""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    Account,
    AccountInsightParams,
    ConversionEvent,
    ConversionEventSendParams,
    Lead,
    LeadForm,
    LeadFormCreateParams,
    LeadFormLeadListParams,
    LeadFormListParams,
    LeadFormSettings,
    LeadFormSettingsPutParams,
    LeadListParams,
    MessengerLibraryTemplate,
    MessengerTemplate,
    MessengerTemplateCreateParams,
    MessengerTemplateLibraryListParams,
    MessengerTemplateListParams,
    MetricList,
    PlatformLead,
    PlatformPost,
    PlatformPostInsightParams,
    PlatformPostListParams,
    PostInsightParams,
    ThreadsMentionListParams,
    ThreadsReply,
    ThreadsReplyCreateParams,
    ThreadsReplyJob,
    ThreadsReplyListParams,
    ThreadsReplyVisibility,
    WhatsAppConversationStart,
    WhatsAppConversationStartParams,
    WhatsAppPhone,
    WhatsAppTemplate,
    WhatsAppTemplateCreateParams,
    WhatsAppTemplateListParams,
)
from ..pagination import AsyncPage
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource
from .meta_ads import AsyncMetaAds


class AsyncMetaLeadForms(AsyncAPIResource):
    async def list(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[LeadFormListParams],
    ) -> AsyncPage[LeadForm]:
        """Pages the lead forms of a Page, as the platform lists them."""
        return await self._page(
            "listLeadForms", LeadForm, path={"id": account_id}, query=params, request_options=request_options
        )

    async def create(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[LeadFormCreateParams],
    ) -> LeadForm:
        return await self._call(
            "createLeadForm", LeadForm, path={"id": account_id}, body=params, request_options=request_options
        )

    async def archive(
        self, account_id: str, form_id: str, /, *, request_options: RequestOptions | None = None
    ) -> LeadForm:
        """Archives a lead form of the Page: it stops taking leads, its leads stay."""
        return await self._call(
            "archiveLeadForm", LeadForm, path={"id": account_id, "form_id": form_id}, request_options=request_options
        )

    async def get_settings(
        self, account_id: str, form_id: str, /, *, request_options: RequestOptions | None = None
    ) -> LeadFormSettings:
        """What Opus does with the form's leads: the contact fields answers go to and the answers' scores."""
        return await self._call(
            "getLeadFormSettings",
            LeadFormSettings,
            path={"id": account_id, "form_id": form_id},
            request_options=request_options,
        )

    async def put_settings(
        self,
        account_id: str,
        form_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[LeadFormSettingsPutParams],
    ) -> LeadFormSettings:
        """Replaces the form's settings (`field_map`, `scores`); they apply to leads received afterwards."""
        return await self._call(
            "putLeadFormSettings",
            LeadFormSettings,
            path={"id": account_id, "form_id": form_id},
            body=params,
            request_options=request_options,
        )

    async def list_leads(
        self,
        account_id: str,
        form_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[LeadFormLeadListParams],
    ) -> AsyncPage[PlatformLead]:
        """Pages the leads of one form straight from the platform."""
        return await self._page(
            "listLeadFormLeads",
            PlatformLead,
            path={"id": account_id, "form_id": form_id},
            query=params,
            request_options=request_options,
        )


class AsyncMetaLeads(AsyncAPIResource):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.forms = AsyncMetaLeadForms(transport)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[LeadListParams]
    ) -> AsyncPage[Lead]:
        """Pages the leads Opus received; filter with `workspace_id`, `account_id` and the form."""
        return await self._page("listLeads", Lead, query=params, request_options=request_options)


class AsyncMetaInsights(AsyncAPIResource):
    async def account(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AccountInsightParams],
    ) -> MetricList:
        """Metrics of a connected account. Always one page."""
        return await self._call(
            "getAccountInsights", MetricList, path={"id": account_id}, query=params, request_options=request_options
        )

    async def post(
        self,
        post_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[PostInsightParams],
    ) -> MetricList:
        """Metrics of a post published through Opus (`post_...`). Always one page."""
        return await self._call(
            "getPostInsights", MetricList, path={"id": post_id}, query=params, request_options=request_options
        )

    async def platform_post(
        self,
        account_id: str,
        platform_post_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[PlatformPostInsightParams],
    ) -> MetricList:
        """Metrics of any post of the account, by the platform's id of the post. Always one page."""
        return await self._call(
            "getPlatformPostInsights",
            MetricList,
            path={"id": account_id, "post_id": platform_post_id},
            query=params,
            request_options=request_options,
        )

    async def list_platform_posts(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[PlatformPostListParams],
    ) -> AsyncPage[PlatformPost]:
        """Pages the account's posts as the platform lists them, including those not published through Opus."""
        return await self._page(
            "listPlatformPosts", PlatformPost, path={"id": account_id}, query=params, request_options=request_options
        )


class AsyncMetaThreads(AsyncAPIResource):
    async def list_replies(
        self,
        account_id: str,
        media_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ThreadsReplyListParams],
    ) -> AsyncPage[ThreadsReply]:
        """Pages the replies under a Threads post or reply."""
        return await self._page(
            "listThreadsReplies",
            ThreadsReply,
            path={"id": account_id, "media_id": media_id},
            query=params,
            request_options=request_options,
        )

    async def list_mentions(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ThreadsMentionListParams],
    ) -> AsyncPage[ThreadsReply]:
        """Pages the posts that mention the connected profile."""
        return await self._page(
            "listThreadsMentions", ThreadsReply, path={"id": account_id}, query=params, request_options=request_options
        )

    async def create_reply(
        self,
        account_id: str,
        media_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ThreadsReplyCreateParams],
    ) -> ThreadsReplyJob:
        """Replies under a Threads post or reply.

        Returns the `threads_reply_job` the API answered (`202`, `status: queued`): the reply is published in the
        background. Read it again with `retrieve_reply_job`; it ends `published` or `failed`.
        """
        return await self._call(
            "createThreadsReply",
            ThreadsReplyJob,
            path={"id": account_id, "media_id": media_id},
            body=params,
            request_options=request_options,
        )

    async def retrieve_reply_job(
        self, account_id: str, job_id: str, /, *, request_options: RequestOptions | None = None
    ) -> ThreadsReplyJob:
        """One reply job (`trj_...`) with its status and, once published, its `provider_id`."""
        return await self._call(
            "getThreadsReplyJob",
            ThreadsReplyJob,
            path={"id": account_id, "job_id": job_id},
            request_options=request_options,
        )

    async def hide_reply(
        self, account_id: str, reply_id: str, /, *, request_options: RequestOptions | None = None
    ) -> ThreadsReplyVisibility:
        return await self._call(
            "hideThreadsReply",
            ThreadsReplyVisibility,
            path={"id": account_id, "reply_id": reply_id},
            request_options=request_options,
        )

    async def unhide_reply(
        self, account_id: str, reply_id: str, /, *, request_options: RequestOptions | None = None
    ) -> ThreadsReplyVisibility:
        return await self._call(
            "unhideThreadsReply",
            ThreadsReplyVisibility,
            path={"id": account_id, "reply_id": reply_id},
            request_options=request_options,
        )


class AsyncMetaWhatsAppTemplates(AsyncAPIResource):
    async def list(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WhatsAppTemplateListParams],
    ) -> AsyncPage[WhatsAppTemplate]:
        return await self._page(
            "listWhatsAppTemplates",
            WhatsAppTemplate,
            path={"id": account_id},
            query=params,
            request_options=request_options,
        )

    async def create(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WhatsAppTemplateCreateParams],
    ) -> WhatsAppTemplate:
        """Submits a template for the platform's review."""
        return await self._call(
            "createWhatsAppTemplate",
            WhatsAppTemplate,
            path={"id": account_id},
            body=params,
            request_options=request_options,
        )


class AsyncMetaWhatsApp(AsyncAPIResource):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.templates = AsyncMetaWhatsAppTemplates(transport)

    async def retrieve_phone(
        self, account_id: str, /, *, request_options: RequestOptions | None = None
    ) -> WhatsAppPhone:
        """The phone number of the WhatsApp account with its quality and limits."""
        return await self._call(
            "getWhatsAppPhone", WhatsAppPhone, path={"id": account_id}, request_options=request_options
        )

    async def start_conversation(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WhatsAppConversationStartParams],
    ) -> WhatsAppConversationStart:
        """Opens a conversation with a template message; returns the conversation and the message."""
        return await self._call(
            "startWhatsAppConversation",
            WhatsAppConversationStart,
            path={"id": account_id},
            body=params,
            request_options=request_options,
        )


class AsyncMetaMessengerTemplates(AsyncAPIResource):
    async def list(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessengerTemplateListParams],
    ) -> AsyncPage[MessengerTemplate]:
        """The utility templates of a Facebook Page account with their review status."""
        return await self._page(
            "listMessengerTemplates",
            MessengerTemplate,
            path={"id": account_id},
            query=params,
            request_options=request_options,
        )

    async def create(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessengerTemplateCreateParams],
    ) -> MessengerTemplate:
        """Creates a utility template on the Page; the platform reviews it within seconds."""
        return await self._call(
            "createMessengerTemplate",
            MessengerTemplate,
            path={"id": account_id},
            body=params,
            request_options=request_options,
        )

    async def retrieve(
        self, account_id: str, template_id: str, /, *, request_options: RequestOptions | None = None
    ) -> MessengerTemplate:
        """One template of the Page by the platform's id, with its status read live."""
        return await self._call(
            "getMessengerTemplate",
            MessengerTemplate,
            path={"id": account_id, "template_id": template_id},
            request_options=request_options,
        )

    async def list_library(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[MessengerTemplateLibraryListParams],
    ) -> AsyncPage[MessengerLibraryTemplate]:
        """Searches the platform's library of ready-made utility templates."""
        return await self._page(
            "listMessengerTemplateLibrary",
            MessengerLibraryTemplate,
            path={"id": account_id},
            query=params,
            request_options=request_options,
        )


class AsyncMetaMessenger(AsyncAPIResource):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.templates = AsyncMetaMessengerTemplates(transport)


class AsyncMetaConversions(AsyncAPIResource):
    async def send(
        self,
        conversation_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[ConversionEventSendParams],
    ) -> ConversionEvent:
        """Reports a conversion event (Conversions API) for the person of a conversation."""
        return await self._call(
            "sendConversionEvent",
            ConversionEvent,
            path={"id": conversation_id},
            body=params,
            request_options=request_options,
        )

    async def link_dataset(self, account_id: str, /, *, request_options: RequestOptions | None = None) -> Account:
        """Links a WhatsApp account's dataset: the one Meta keeps for its WhatsApp Business Account."""
        return await self._call(
            "linkConversionsDataset", Account, path={"id": account_id}, request_options=request_options
        )


class AsyncMeta:
    """`opus.meta`: the resources that exist only on Meta platforms."""

    def __init__(self, transport: AsyncTransport) -> None:
        self.leads = AsyncMetaLeads(transport)
        self.ads = AsyncMetaAds(transport)
        self.insights = AsyncMetaInsights(transport)
        self.threads = AsyncMetaThreads(transport)
        self.whatsapp = AsyncMetaWhatsApp(transport)
        self.messenger = AsyncMetaMessenger(transport)
        self.conversions = AsyncMetaConversions(transport)
