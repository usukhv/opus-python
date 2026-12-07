"""The model as the agent loop sees it: an OpenAI-compatible chat completions call with tools (OpenAI, Gemini's
OpenAI endpoint, Ollama, vLLM and others). Plain httpx, no provider SDK; any `ChatFn` will do, a test fake too."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import httpx

ChatMessage = dict[str, Any]
"""A chat completions message: `system`, `user`, `assistant` (with `tool_calls`) or `tool` (with `tool_call_id`)."""

ChatTool = dict[str, Any]
"""A tool as chat completions take it: `{"type": "function", "function": {name, description, parameters}}`."""

ChatFn = Callable[[list[ChatMessage], list[ChatTool]], ChatMessage]
"""One turn: the conversation so far and the tools, to the model's next assistant message."""


def chat_completions(
    *,
    base_url: str,
    api_key: str,
    model: str,
    attempts: int = 3,
    backoff: float = 0.5,
    http_client: httpx.Client | None = None,
) -> ChatFn:
    """A `ChatFn` over an OpenAI-compatible API. A failed call is repeated (`attempts`, exponential backoff from
    `backoff` seconds); it raises once every attempt failed, and the agent then hands off."""
    http = http_client or httpx.Client(timeout=60)
    url = base_url.rstrip("/") + "/chat/completions"

    def chat(messages: list[ChatMessage], tools: list[ChatTool]) -> ChatMessage:
        payload = {"model": model, "messages": messages, "tools": tools, "tool_choice": "auto"}
        last: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                response = http.post(url, json=payload, headers={"authorization": f"Bearer {api_key}"})
                response.raise_for_status()
                message = ((response.json().get("choices") or [{}])[0]).get("message") or {}
                answer: ChatMessage = {"role": "assistant", "content": message.get("content")}
                if message.get("tool_calls"):
                    answer["tool_calls"] = message["tool_calls"]
                return answer
            except (httpx.HTTPError, ValueError, KeyError, IndexError, AttributeError) as error:
                last = error
                print(f"model attempt {attempt} of {attempts} failed: {error}")
                if attempt < attempts:
                    time.sleep(backoff * 2 ** (attempt - 1))
        raise RuntimeError("the model is unavailable") from last

    return chat
