"""Unified LLM client over OpenAI-compatible endpoints.

All supported providers (Ollama, OpenAI, Anthropic, Gemini, Groq,
OpenRouter) expose an OpenAI-compatible /chat/completions endpoint,
so one thin wrapper covers them all.
"""
import os

from openai import OpenAI

from config.settings import PROVIDERS


class LLMClient:
    def __init__(self, provider: str, model: str | None = None, api_key: str | None = None):
        if provider not in PROVIDERS:
            raise ValueError(f"Unknown provider '{provider}'. Choose from: {list(PROVIDERS)}")
        cfg = PROVIDERS[provider]
        self.provider = provider
        self.model = model or cfg["default_model"]

        key_env = cfg["api_key_env"]
        key = api_key or (os.getenv(key_env, "") if key_env else "")
        if key_env and not key:
            raise ValueError(
                f"No API key for '{provider}'. Set {key_env} in .env or enter it in the sidebar."
            )
        # Ollama ignores the key but the SDK requires a non-empty string.
        self.client = OpenAI(base_url=cfg["base_url"], api_key=key or "ollama")

    def chat(self, system: str, user: str, temperature: float = 0.7,
             json_mode: bool = False, max_tokens: int = 8192) -> str:
        kwargs = {}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
        except Exception:
            if not json_mode:
                raise
            # Some backends reject response_format; retry without it and
            # rely on the prompt's JSON instructions.
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
        return resp.choices[0].message.content or ""
