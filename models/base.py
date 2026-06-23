"""Base model client interface."""
from abc import ABC, abstractmethod
from typing import Optional


class ModelClient(ABC):
    """Abstract base class for LLM model clients."""

    def __init__(self, model_name: str, config: dict):
        """
        Args:
            model_name: Human-readable name (e.g. "GPT-4o-mini")
            config: Configuration dict for this model
        """
        self.model_name = model_name
        self.config = config

    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Send a prompt to the model and return the text response."""
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(model_name={self.model_name!r})"
