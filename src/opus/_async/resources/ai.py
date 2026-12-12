"""The AI gateway: models, chat completions and embeddings on the balance, own provider keys and token caps."""

from __future__ import annotations

from typing_extensions import Unpack

from ..._base import RequestOptions
from ...types import (
    AIModelList,
    AIProviderKey,
    AIProviderKeyCreateParams,
    AIProviderKeyListParams,
    AIProviderKeyUpdateParams,
    AITokenCap,
    AITokenCapListParams,
    AITokenCapSetParams,
    ChatCompletion,
    ChatCompletionCreateParams,
    EmbeddingCreateParams,
    Embeddings,
)
from ..pagination import AsyncPage
from ..transport import AsyncTransport
from ._resource import AsyncAPIResource
from .hosted_agents import (
    AsyncAgentEvalRuns,
    AsyncAgentEvals,
    AsyncAgentRuns,
    AsyncAgentSchedules,
    AsyncAgentSuggestions,
    AsyncHostedAgents,
)
from .memories import AsyncAgentMemories


class AsyncAIProviderKeys(AsyncAPIResource):
    """A workspace's own keys of model providers.

    The workspace's keys' calls to that provider's models run on the key and are billed by the platform fee
    (`ai_byo_tokens`). A key is never returned, only its last four characters.
    """

    async def create(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AIProviderKeyCreateParams]
    ) -> AIProviderKey:
        """Connects a workspace's key of a provider (`anthropic`, `openai`, `google`, or `open` with `base_url`)."""
        return await self._call("createAIProviderKey", AIProviderKey, body=params, request_options=request_options)

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AIProviderKeyListParams]
    ) -> AsyncPage[AIProviderKey]:
        """Pages the keys, newest first; filter by `workspace_id`."""
        return await self._page("listAIProviderKeys", AIProviderKey, query=params, request_options=request_options)

    async def retrieve(self, id: str, /, *, request_options: RequestOptions | None = None) -> AIProviderKey:
        """One key (`aipk_...`)."""
        return await self._call("getAIProviderKey", AIProviderKey, path={"id": id}, request_options=request_options)

    async def update(
        self, id: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[AIProviderKeyUpdateParams]
    ) -> AIProviderKey:
        """Replaces the key, an open host's `base_url`, or the `status` (`active`, `disabled`)."""
        return await self._call(
            "updateAIProviderKey", AIProviderKey, path={"id": id}, body=params, request_options=request_options
        )

    async def delete(self, id: str, /, *, request_options: RequestOptions | None = None) -> AIProviderKey:
        """Deletes a key; the workspace's calls run on Opus's key again."""
        return await self._call("deleteAIProviderKey", AIProviderKey, path={"id": id}, request_options=request_options)


class AsyncAITokenCaps(AsyncAPIResource):
    """Token caps per UTC day and month; a call past one answers `429 ai_cap_reached`. An organization key's."""

    async def list(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[AITokenCapListParams]
    ) -> AsyncPage[AITokenCap]:
        """Pages the caps that are set, each with what its day and month used."""
        return await self._page("listAITokenCaps", AITokenCap, query=params, request_options=request_options)

    async def retrieve(self, subject: str, /, *, request_options: RequestOptions | None = None) -> AITokenCap:
        """The caps and usage of the organization (`org_...`), a workspace (`ws_...`) or a key (`key_...`)."""
        return await self._call("getAITokenCap", AITokenCap, path={"subject": subject}, request_options=request_options)

    async def set(
        self, subject: str, /, *, request_options: RequestOptions | None = None, **params: Unpack[AITokenCapSetParams]
    ) -> AITokenCap:
        """Sets the daily and monthly caps of a subject; `None` is none, both `None` remove them."""
        return await self._call(
            "setAITokenCap", AITokenCap, path={"subject": subject}, body=params, request_options=request_options
        )


class AsyncAI(AsyncAPIResource):
    """The AI gateway: Claude, OpenAI, Gemini and open models behind one OpenAI-compatible API, on the balance.

    These methods answer whole; to stream a chat completion, point the OpenAI SDK at `https://api.opus.mn/v1/ai`.
    """

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.provider_keys = AsyncAIProviderKeys(transport)
        """A workspace's own keys of model providers."""
        self.token_caps = AsyncAITokenCaps(transport)
        """The token caps of the organization, its workspaces and its keys."""
        self.agents = AsyncHostedAgents(transport)
        """Hosted agents that Opus runs on messages, comments and leads (`/v1/ai/agents`)."""
        self.agent_runs = AsyncAgentRuns(transport)
        """The runs of the hosted agents, with their steps."""
        self.agent_evals = AsyncAgentEvals(transport)
        """The eval sets of the hosted agents and their runs."""
        self.agent_eval_runs = AsyncAgentEvalRuns(transport)
        """The runs of the eval sets, with each question's result."""
        self.agent_schedules = AsyncAgentSchedules(transport)
        """The schedules of the hosted agents (`/v1/ai/agent_schedules`)."""
        self.agent_suggestions = AsyncAgentSuggestions(transport)
        """The suggestions of the hosted agents' daily review, accepted or dismissed."""
        self.memories = AsyncAgentMemories(transport)
        """What the hosted agents and workspaces remember: proposals for review, then active and pinned memories."""

    async def list_models(self, *, request_options: RequestOptions | None = None) -> AIModelList:
        """Every model with whether this key can call it now (`available`)."""
        return await self._call("listAIModels", AIModelList, request_options=request_options)

    async def create_chat_completion(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[ChatCompletionCreateParams]
    ) -> ChatCompletion:
        """Runs a chat model on the messages; the balance holds the most it could cost until it answers."""
        body = {**params, "stream": False}
        return await self._call("createChatCompletion", ChatCompletion, body=body, request_options=request_options)

    async def create_embeddings(
        self, *, request_options: RequestOptions | None = None, **params: Unpack[EmbeddingCreateParams]
    ) -> Embeddings:
        """Returns a vector for each input text from an embedding model."""
        return await self._call("createEmbeddings", Embeddings, body=params, request_options=request_options)
