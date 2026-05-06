"""LLM model client interface.

V0.1 provides a dummy client for rule-based fallback.
V0.2+ will integrate with OpenAI-compatible APIs.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class ModelResponse:
    """Response from a model client."""

    text: str
    model_name: str = "unknown"
    usage: dict | None = None


class BaseModelClient(ABC):
    """Abstract base for all model clients."""

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str = "") -> ModelResponse:
        """Generate a response from the model."""
        ...


class DummyModelClient(BaseModelClient):
    """A dummy model client that returns placeholder responses.

    Used when no API key is configured. Allows the game to run
    without any external LLM dependency.
    """

    def generate(self, prompt: str, system_prompt: str = "") -> ModelResponse:
        return ModelResponse(
            text="[Dummy response — no LLM configured]",
            model_name="dummy",
        )


class OpenAICompatibleClient(BaseModelClient):
    """Placeholder for OpenAI-compatible API integration (V0.2+).

    This will use the openai Python package to call an API endpoint
    configured via OPENAI_BASE_URL and OPENAI_API_KEY environment variables.
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model_name: str = "gpt-4o-mini",
    ):
        import os

        self.base_url = base_url or os.getenv("OPENAI_BASE_URL", "")
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.model_name = model_name or os.getenv("MODEL_NAME", "gpt-4o-mini")

    def generate(self, prompt: str, system_prompt: str = "") -> ModelResponse:
        """Placeholder — not implemented in V0.1."""
        raise NotImplementedError(
            "OpenAICompatibleClient is not implemented in V0.1. "
            "Use DummyModelClient or wait for V0.2+."
        )


def create_model_client() -> BaseModelClient:
    """Factory: create the appropriate model client based on configuration.

    If OPENAI_API_KEY is set in the environment, attempts to use
    OpenAICompatibleClient. Otherwise, falls back to DummyModelClient.
    """
    import os

    api_key = os.getenv("OPENAI_API_KEY", "")
    if api_key and api_key != "sk-your-key-here":
        return OpenAICompatibleClient()
    return DummyModelClient()
