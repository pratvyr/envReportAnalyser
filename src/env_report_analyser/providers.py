"""Provider-agnostic LLM client.

One chat-completion shape (messages in, text out) for every provider:
- MockProvider: offline, deterministic, rule-based. The default. It does
  extractive summarisation and echoes structured hints; it is NOT an LLM
  and its output is labelled as such.
- ClaudeProvider / OpenAIProvider: real HTTP calls via urllib, only used
  when LLM_PROVIDER is set AND the matching API key env var exists.
  Keys are never hardcoded and never logged. Tests never touch these.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from .config import Config
from .summarise import extractive_summary

log = logging.getLogger(__name__)


@dataclass
class ChatMessage:
    role: str       # system | user | assistant
    content: str


@dataclass
class ChatResponse:
    text: str
    provider: str
    model: str
    usage: dict = field(default_factory=dict)


class ProviderError(RuntimeError):
    pass


class MockProvider:
    name = "mock"
    model = "rule-based-mock-v1"

    def complete(self, messages: list, max_tokens: int = 512) -> ChatResponse:
        user_text = "\n".join(m.content for m in messages if m.role == "user")
        # The analyser passes the raw report after a marker line.
        report = user_text.split("REPORT:\n", 1)[-1].strip()
        summary = extractive_summary(report, max_sentences=3)
        text = (
            "[mock provider - rule-based, not an LLM] " + summary
            if summary else "[mock provider] empty report, nothing to summarise."
        )
        return ChatResponse(text=text, provider=self.name, model=self.model)


class _HttpProvider:
    name = "http"
    url = ""
    default_model = ""

    def __init__(self, api_key: str, model: str = ""):
        if not api_key:
            raise ProviderError(
                f"{self.name} provider selected but its API key env var is not set")
        self._api_key = api_key
        self.model = model or self.default_model

    def _headers(self) -> dict:
        raise NotImplementedError

    def _payload(self, messages, max_tokens) -> dict:
        raise NotImplementedError

    def _parse(self, data: dict) -> str:
        raise NotImplementedError

    def complete(self, messages: list, max_tokens: int = 512) -> ChatResponse:
        body = json.dumps(self._payload(messages, max_tokens)).encode("utf-8")
        req = urllib.request.Request(self.url, data=body, method="POST",
                                     headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise ProviderError(f"{self.name} request failed: {exc}") from exc
        return ChatResponse(text=self._parse(data), provider=self.name,
                            model=self.model, usage=data.get("usage", {}))


class ClaudeProvider(_HttpProvider):
    name = "claude"
    url = "https://api.anthropic.com/v1/messages"
    default_model = "claude-sonnet-4-5"

    def _headers(self):
        return {"content-type": "application/json", "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01"}

    def _payload(self, messages, max_tokens):
        system = "\n".join(m.content for m in messages if m.role == "system")
        return {"model": self.model, "max_tokens": max_tokens, "system": system,
                "messages": [{"role": m.role, "content": m.content}
                             for m in messages if m.role != "system"]}

    def _parse(self, data):
        blocks = data.get("content", [])
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")


class OpenAIProvider(_HttpProvider):
    name = "openai"
    url = "https://api.openai.com/v1/chat/completions"
    default_model = "gpt-4o-mini"

    def _headers(self):
        return {"content-type": "application/json",
                "Authorization": f"Bearer {self._api_key}"}

    def _payload(self, messages, max_tokens):
        return {"model": self.model, "max_tokens": max_tokens,
                "messages": [{"role": m.role, "content": m.content} for m in messages]}

    def _parse(self, data):
        choices = data.get("choices", [])
        return choices[0]["message"]["content"] if choices else ""


def get_provider(config: Config):
    """Factory. Unknown/misconfigured providers fail loudly, never silently
    fall back to a network call."""
    name = (config.provider or "mock").lower()
    if name == "mock":
        return MockProvider()
    if name == "claude":
        return ClaudeProvider(config.anthropic_api_key, config.model)
    if name == "openai":
        return OpenAIProvider(config.openai_api_key, config.model)
    raise ProviderError(f"unknown LLM_PROVIDER {name!r} (use mock|claude|openai)")
