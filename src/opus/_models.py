"""The base class of every model the SDK returns."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, PrivateAttr

if TYPE_CHECKING:
    from ._response import APIResponse


class OpusModel(BaseModel):
    """A resource as the API sent it. Members use the API's own names (`external_id`, `has_more`).

    Members the SDK does not know yet (the API adds them within a version) are kept and readable as attributes
    and through `to_dict()`.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True, protected_namespaces=())

    _api_response: APIResponse | None = PrivateAttr(default=None)

    @property
    def api_response(self) -> APIResponse | None:
        """What the response's headers say (request id, rate limit, Idempotent-Replayed).

        Set on the object a client method returned; None on objects nested in it or built by hand.
        """
        return self._api_response

    def to_dict(self) -> dict[str, Any]:
        """The resource as JSON-ready data, as on the wire."""
        return self.model_dump(mode="json", by_alias=True)
