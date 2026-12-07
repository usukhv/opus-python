"""A model behind an OpenAI-compatible chat completions API (OpenAI, Gemini's OpenAI endpoint, Ollama, vLLM and
others), deciding through function calling: the model calls `reply` or `handoff`. Plain httpx, no provider SDK."""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from .model import AgentDecision, AgentInput, Handoff, ModelFn, Reply


def _function(name: str, description: str, member: str, about: str) -> dict[str, Any]:
    parameters = {
        "type": "object",
        "properties": {member: {"type": "string", "description": about}},
        "required": [member],
        "additionalProperties": False,
    }
    return {"type": "function", "function": {"name": name, "description": description, "parameters": parameters}}


TOOLS = [
    _function("reply", "Send this text to the customer as the answer.", "text", "The answer as the customer reads it."),
    _function(
        "handoff",
        "Hand the conversation to a person of the business instead of answering.",
        "reason",
        "Why a person should take over, in one sentence.",
    ),
]


def _messages(model_input: AgentInput) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": model_input.instructions}]
    for line in model_input.transcript:
        messages.append({"role": "user" if line.role == "customer" else "assistant", "content": line.text})
    return messages


def decision_of(completion: dict[str, Any]) -> AgentDecision:
    """The decision of a completion: its first tool call, or its text as a reply when the model wrote one instead."""
    message = (completion.get("choices") or [{}])[0].get("message") or {}
    calls = message.get("tool_calls") or []
    function = calls[0].get("function", {}) if calls else {}
    args = json.loads(function.get("arguments") or "{}")
    if function.get("name") == "reply" and str(args.get("text", "")).strip():
        return Reply(str(args["text"]))
    if function.get("name") == "handoff":
        return Handoff(str(args.get("reason") or "asked for a person"))
    text = (message.get("content") or "").strip()
    return Reply(text) if text else Handoff("the model gave no answer")


def chat_completions_model(
    *,
    base_url: str,
    api_key: str,
    model: str,
    attempts: int = 3,
    backoff: float = 0.5,
    http_client: httpx.Client | None = None,
) -> ModelFn:
    """The model as a `ModelFn`. A failed call is repeated (`attempts`, exponential backoff from `backoff` seconds);
    when every attempt fails the decision is a handoff, so the customer gets a person rather than silence."""
    http = http_client or httpx.Client(timeout=60)
    url = base_url.rstrip("/") + "/chat/completions"

    def decide(model_input: AgentInput) -> AgentDecision:
        payload = {"model": model, "messages": _messages(model_input), "tools": TOOLS, "tool_choice": "required"}
        for attempt in range(1, attempts + 1):
            try:
                response = http.post(url, json=payload, headers={"authorization": f"Bearer {api_key}"})
                response.raise_for_status()
                return decision_of(response.json())
            except (httpx.HTTPError, ValueError, KeyError, IndexError, AttributeError) as error:
                print(f"model attempt {attempt} of {attempts} failed: {error}")
                if attempt < attempts:
                    time.sleep(backoff * 2 ** (attempt - 1))
        return Handoff("the assistant is unavailable")

    return decide
