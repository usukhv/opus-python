"""opus: the Python client for the Opus API.

    from opus import Opus

    opus = Opus()  # reads OPUS_API_KEY
    me = opus.me.retrieve()

`AsyncOpus` is the same client for asyncio. License: MIT.
"""

from ._async.client import AsyncOpus
from ._async.pagination import AsyncPage
from ._async.poll import DEFAULT_POLL_INTERVAL, DEFAULT_WAIT_TIMEOUT
from ._base import DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT, ENVIRONMENTS, Environment, HttpMethod, RequestOptions
from ._events import EVENT_TYPES, Event, UnknownEvent, parse_event
from ._models import OpusModel
from ._response import APIResponse, RateLimit
from ._sync.client import Opus
from ._sync.pagination import Page
from ._version import API_VERSION, SDK_VERSION
from .errors import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    InternalServerError,
    NotFoundError,
    OpusAPIError,
    OpusConnectionError,
    OpusError,
    OpusTimeoutError,
    OpusWaitTimeoutError,
    PaymentRequiredError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
    WebhookVerificationError,
)
from .webhooks import DEFAULT_TOLERANCE_SECONDS, WebhookSecret, unwrap_webhook, verify_webhook

__version__ = SDK_VERSION

__all__ = [
    "API_VERSION",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_POLL_INTERVAL",
    "DEFAULT_TIMEOUT",
    "DEFAULT_TOLERANCE_SECONDS",
    "DEFAULT_WAIT_TIMEOUT",
    "ENVIRONMENTS",
    "EVENT_TYPES",
    "SDK_VERSION",
    "APIResponse",
    "AsyncOpus",
    "AsyncPage",
    "AuthenticationError",
    "BadRequestError",
    "ConflictError",
    "Environment",
    "Event",
    "HttpMethod",
    "InternalServerError",
    "NotFoundError",
    "Opus",
    "OpusAPIError",
    "OpusConnectionError",
    "OpusError",
    "OpusModel",
    "OpusTimeoutError",
    "OpusWaitTimeoutError",
    "Page",
    "PaymentRequiredError",
    "PermissionDeniedError",
    "RateLimit",
    "RateLimitError",
    "RequestOptions",
    "UnknownEvent",
    "UnprocessableEntityError",
    "WebhookSecret",
    "WebhookVerificationError",
    "parse_event",
    "unwrap_webhook",
    "verify_webhook",
]
