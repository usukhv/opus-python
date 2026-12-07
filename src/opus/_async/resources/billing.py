"""The prepaid balance: what is available and reserved, the free tier, the monthly spend limit and the rated usage."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    BillingBalance,
    BillingPayment,
    BillingPaymentListParams,
    BillingSpendLimitParams,
    BillingSubscription,
    BillingUsageList,
    BillingUsageParams,
    BillingWorkspaceSpendLimit,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncBilling(AsyncAPIResource):
    """The organization's prepaid balance.

    A send that costs money and does not fit is refused with `PaymentRequiredError` (402: `insufficient_balance`,
    `spend_limit_reached`, `billing_account_required`).
    """

    async def balance(self, *, request_options: RequestOptions | None = None) -> BillingBalance:
        """Available, reserved and spendable money, this month's free tier and the spend limit."""
        return await self._call("getBillingBalance", BillingBalance, request_options=request_options)

    async def usage(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[BillingUsageParams]
    ) -> BillingUsageList:
        """The rated usage per UTC day, meter and dimension, with the free tier and the cost. Always one page."""
        return await self._call("listBillingUsage", BillingUsageList, query=params, request_options=request_options)

    async def set_spend_limit(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[BillingSpendLimitParams]
    ) -> BillingBalance:
        """Sets the monthly spend limit in minor units of the account's currency; `monthly_limit=None` removes it."""
        return await self._call("setBillingSpendLimit", BillingBalance, body=params, request_options=request_options)

    async def workspace_spend_limit(
        self, workspace_id: str, /, *, request_options: RequestOptions | None = None
    ) -> BillingWorkspaceSpendLimit:
        """The monthly spend limit of a workspace (`ws_...`) and what its sends took this month."""
        return await self._call(
            "getBillingWorkspaceSpendLimit",
            BillingWorkspaceSpendLimit,
            path={"id": workspace_id},
            request_options=request_options,
        )

    async def set_workspace_spend_limit(
        self,
        workspace_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[BillingSpendLimitParams],
    ) -> BillingWorkspaceSpendLimit:
        """Sets a workspace's own monthly spend limit in minor units; `monthly_limit=None` removes it."""
        return await self._call(
            "setBillingWorkspaceSpendLimit",
            BillingWorkspaceSpendLimit,
            path={"id": workspace_id},
            body=params,
            request_options=request_options,
        )

    async def list_payments(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[BillingPaymentListParams]
    ) -> AsyncPage[BillingPayment]:
        """Pages the payments into the balance, newest first: console top-ups (Stripe, Wire) and auto-recharges."""
        return await self._page("listBillingPayments", BillingPayment, query=params, request_options=request_options)

    async def retrieve_payment(
        self, payment_id: str, /, *, request_options: RequestOptions | None = None
    ) -> BillingPayment:
        """One payment (`pay_...`) with its status."""
        return await self._call(
            "getBillingPayment", BillingPayment, path={"id": payment_id}, request_options=request_options
        )

    async def subscription(self, *, request_options: RequestOptions | None = None) -> BillingSubscription:
        """The monthly plan: status (`none` without one), price, included credit, period and `paid_until`."""
        return await self._call("getBillingSubscription", BillingSubscription, request_options=request_options)
