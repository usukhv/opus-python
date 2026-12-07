"""Events: the union of the generated event models, and how a JSON event becomes one of them."""

from __future__ import annotations

from typing import Any, TypeAlias, cast

from ._generated.events import EVENT_MODELS, KnownEvent
from ._models import OpusModel


class UnknownEvent(OpusModel):
    """An event of a type this SDK version has no model for.

    The API may add event types within a version. Such an event is not an error: it is returned as this model,
    with `data` as plain data, so a receiver can ignore it or read it by hand.
    """

    id: str
    type: str
    created_at: str | None = None
    api_version: str | None = None
    workspace_id: str | None = None
    data: dict[str, Any]


Event: TypeAlias = KnownEvent | UnknownEvent
"""Any event of the event log and of webhook deliveries. Tell them apart with `isinstance` or `match`."""

EVENT_TYPES: tuple[str, ...] = tuple(EVENT_MODELS)
"""The event types this SDK version has a model for."""


def parse_event(data: object) -> Event:
    """The model of a JSON event, chosen by its `type`; `UnknownEvent` for a type the SDK does not know.

    Raises pydantic's `ValidationError` when the data is not an event, or not the event its `type` says.
    """
    kind = data.get("type") if isinstance(data, dict) else None
    model = EVENT_MODELS.get(kind, UnknownEvent) if isinstance(kind, str) else UnknownEvent
    return cast(Event, model.model_validate(data))
