"""Meta ads of a connected ad account: campaigns, ad sets, ads and their insights."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    AdCampaignCreateParams,
    AdCampaignListParams,
    AdCreateParams,
    AdInsightList,
    AdInsightParams,
    AdListParams,
    AdObject,
    AdObjectUpdateParams,
    AdSetCreateParams,
    AdSetListParams,
    WelcomeMessageFlow,
    WelcomeMessageFlowCreateParams,
    WelcomeMessageFlowDeleted,
    WelcomeMessageFlowList,
)
from ..pagination import AsyncPage
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource


class AsyncMetaAdCampaigns(AsyncAPIResource):
    async def list(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdCampaignListParams],
    ) -> AsyncPage[AdObject]:
        return await self._page(
            "listAdCampaigns", AdObject, path={"id": account_id}, query=params, request_options=request_options
        )

    async def create(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdCampaignCreateParams],
    ) -> AdObject:
        return await self._call(
            "createAdCampaign", AdObject, path={"id": account_id}, body=params, request_options=request_options
        )


class AsyncMetaAdSets(AsyncAPIResource):
    async def list(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdSetListParams],
    ) -> AsyncPage[AdObject]:
        return await self._page(
            "listAdSets", AdObject, path={"id": account_id}, query=params, request_options=request_options
        )

    async def create(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdSetCreateParams],
    ) -> AdObject:
        return await self._call(
            "createAdSet", AdObject, path={"id": account_id}, body=params, request_options=request_options
        )


class AsyncMetaAdsAds(AsyncAPIResource):
    async def list(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdListParams],
    ) -> AsyncPage[AdObject]:
        return await self._page(
            "listAds", AdObject, path={"id": account_id}, query=params, request_options=request_options
        )

    async def create(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdCreateParams],
    ) -> AdObject:
        return await self._call(
            "createAd", AdObject, path={"id": account_id}, body=params, request_options=request_options
        )


class AsyncMetaWelcomeMessageFlows(AsyncAPIResource):
    """The welcome messages of click-to-message ads: a Page's flows or a WhatsApp account's sequences."""

    async def list(
        self, account_id: str, /, *, request_options: RequestOptions | None = None
    ) -> WelcomeMessageFlowList:
        """The account's flows or sequences, read from the platform. Always one page."""
        return await self._call(
            "listWelcomeMessageFlows", WelcomeMessageFlowList, path={"id": account_id}, request_options=request_options
        )

    async def create(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[WelcomeMessageFlowCreateParams],
    ) -> WelcomeMessageFlow:
        return await self._call(
            "createWelcomeMessageFlow",
            WelcomeMessageFlow,
            path={"id": account_id},
            body=params,
            request_options=request_options,
        )

    async def delete(
        self, account_id: str, flow_id: str, /, *, request_options: RequestOptions | None = None
    ) -> WelcomeMessageFlowDeleted:
        """Deletes a flow or sequence no ad uses."""
        return await self._call(
            "deleteWelcomeMessageFlow",
            WelcomeMessageFlowDeleted,
            path={"id": account_id, "flow_id": flow_id},
            request_options=request_options,
        )


class AsyncMetaAds(AsyncAPIResource):
    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.campaigns = AsyncMetaAdCampaigns(transport)
        self.ad_sets = AsyncMetaAdSets(transport)
        self.ads = AsyncMetaAdsAds(transport)
        """The ads themselves (`/ads/ads`)."""
        self.welcome_message_flows = AsyncMetaWelcomeMessageFlows(transport)
        """The welcome messages a click-to-message ad's chat starts with (`/welcome-message-flows`)."""

    async def update_object(
        self,
        account_id: str,
        object_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdObjectUpdateParams],
    ) -> AdObject:
        """Updates a campaign, ad set or ad by the platform's id of the object (for example pause or rename it)."""
        return await self._call(
            "updateAdObject",
            AdObject,
            path={"id": account_id, "object_id": object_id},
            body=params,
            request_options=request_options,
        )

    async def insights(
        self,
        account_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[AdInsightParams],
    ) -> AdInsightList:
        """Insights of the ad account at a `level`, over a `date_preset`. Always one page."""
        return await self._call(
            "getAdInsights", AdInsightList, path={"id": account_id}, query=params, request_options=request_options
        )
