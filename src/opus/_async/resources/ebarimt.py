"""Mongolian tax receipts (e-barimt) for the organization's sellers, through Buildry's e-barimt operator."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    EbarimtMerchant,
    EbarimtMerchantCreateParams,
    EbarimtMerchantListParams,
    EbarimtMerchantVerification,
    EbarimtMerchantVerificationCreateParams,
    EbarimtReceipt,
    EbarimtReceiptIssueParams,
    EbarimtReceiptListParams,
    EbarimtTaxpayer,
)
from ..pagination import AsyncPage
from ._resource import AsyncAPIResource


class AsyncEbarimt(AsyncAPIResource):
    """e-barimt: sellers and their KYC check, taxpayer lookups, receipts and voids.

    A receipt's `lottery` and `qr_data` come only in the answer that issued it: show them to the buyer and never
    store them. The SDK keeps one idempotency key per call, so a retry never issues a second receipt.
    """

    async def create_merchant(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EbarimtMerchantCreateParams]
    ) -> EbarimtMerchant:
        """Registers a seller; it issues once its KYC check passes and it approves Buildry's POS on e-invoice."""
        return await self._call("createEbarimtMerchant", EbarimtMerchant, body=params, request_options=request_options)

    async def list_merchants(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EbarimtMerchantListParams]
    ) -> AsyncPage[EbarimtMerchant]:
        """Pages the sellers, newest first."""
        return await self._page("listEbarimtMerchants", EbarimtMerchant, query=params, request_options=request_options)

    async def retrieve_merchant(
        self, merchant_id: str, /, *, request_options: RequestOptions | None = None
    ) -> EbarimtMerchant:
        """One seller (`emr_...`) with its status."""
        return await self._call(
            "getEbarimtMerchant", EbarimtMerchant, path={"id": merchant_id}, request_options=request_options
        )

    async def create_merchant_verification(
        self,
        merchant_id: str,
        /,
        *,
        request_options: RequestOptions | None = None,
        **params: Unpack[EbarimtMerchantVerificationCreateParams],
    ) -> EbarimtMerchantVerification:
        """Starts a seller's KYC check through DAN and returns the sign-in `url` the person who controls its TIN opens.

        `registration_number` is the company's 7 digit number (organizations only).
        """
        return await self._call(
            "createEbarimtMerchantVerification",
            EbarimtMerchantVerification,
            path={"id": merchant_id},
            body=params,
            request_options=request_options,
        )

    async def taxpayer(self, reg_no: str, /, *, request_options: RequestOptions | None = None) -> EbarimtTaxpayer:
        """Looks an organization up by its 7 digit registration number, or a taxpayer by its TIN."""
        return await self._call(
            "getEbarimtTaxpayer", EbarimtTaxpayer, path={"reg_no": reg_no}, request_options=request_options
        )

    async def issue_receipt(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EbarimtReceiptIssueParams]
    ) -> EbarimtReceipt:
        """Issues a receipt for an active seller; `status == "unknown"` means repeat with the same key later."""
        return await self._call("createEbarimtReceipt", EbarimtReceipt, body=params, request_options=request_options)

    async def list_receipts(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EbarimtReceiptListParams]
    ) -> AsyncPage[EbarimtReceipt]:
        """Pages the receipts, newest first, without lottery numbers."""
        return await self._page("listEbarimtReceipts", EbarimtReceipt, query=params, request_options=request_options)

    async def retrieve_receipt(
        self, receipt_id: str, /, *, request_options: RequestOptions | None = None
    ) -> EbarimtReceipt:
        """One receipt (`erc_...`), without its lottery number."""
        return await self._call(
            "getEbarimtReceipt", EbarimtReceipt, path={"id": receipt_id}, request_options=request_options
        )

    async def void_receipt(
        self, receipt_id: str, /, *, request_options: RequestOptions | None = None
    ) -> EbarimtReceipt:
        """Voids an issued receipt as a whole.

        With an agent key this only asks for the void: the receipt stays issued and its ``void_request`` waits
        for a person (``pending_approval``), who voids it with their own key or declines it.
        """
        return await self._call(
            "voidEbarimtReceipt", EbarimtReceipt, path={"id": receipt_id}, request_options=request_options
        )

    async def cancel_void_request(
        self, receipt_id: str, /, *, request_options: RequestOptions | None = None
    ) -> EbarimtReceipt:
        """Declines the void an agent key asked for; the receipt stays issued."""
        return await self._call(
            "cancelEbarimtVoidRequest", EbarimtReceipt, path={"id": receipt_id}, request_options=request_options
        )
