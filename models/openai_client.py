"""OpenAI-compatible API client (works with OpenAI, Azure, and any OpenAI-proxy)."""
import json
import urllib.request
import urllib.error
from typing import Optional
from .base import ModelClient


class OpenAIClient(ModelClient):
    """Client for OpenAI-compatible chat completion APIs."""

    def __init__(self, model_name: str, config: dict):
        super().__init__(model_name, config)
        self.api_key = config.get("api_key", "")
        self.base_url = config.get("base_url", "https://api.openai.com/v1").rstrip("/")
        self.api_model = config.get("model", model_name)
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 1024)
        self.timeout = config.get("timeout", 30)

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Call OpenAI-compatible chat completion endpoint."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.api_model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            return f"[ERROR: HTTP {e.code}] {body[:200]}"
        except Exception as e:
            return f"[ERROR: {e.__class__.__name__}] {e}"

    @classmethod
    def from_env(cls, model_name: str = "GPT-4o-mini", **overrides):
        """Create client from OPENAI_API_KEY env var."""
        import os
        config = {"api_key": os.environ.get("OPENAI_API_KEY", "")}
        config.update(overrides)
        return cls(model_name, config)
