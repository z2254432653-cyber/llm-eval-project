"""Ollama API client for local model inference."""
import json
import urllib.request
import urllib.error
from typing import Optional
from .base import ModelClient


class OllamaClient(ModelClient):
    """Client for locally running Ollama models."""

    def __init__(self, model_name: str, config: dict):
        super().__init__(model_name, config)
        self.base_url = config.get("base_url", "http://localhost:11434").rstrip("/")
        self.api_model = config.get("model", model_name.lower().replace("-", ""))
        self.temperature = config.get("temperature", 0.7)
        self.timeout = config.get("timeout", 60)

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Call Ollama generate endpoint."""
        payload = {
            "model": self.api_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        if system_prompt:
            payload["system"] = system_prompt

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result.get("response", "").strip()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            return f"[ERROR: HTTP {e.code}] {body[:200]}"
        except Exception as e:
            return f"[ERROR: {e.__class__.__name__}] {e}"
