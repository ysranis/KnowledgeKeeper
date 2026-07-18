from __future__ import annotations
import os
from pydantic_ai import Agent
from knowledgekeeper.config import Config


def make_agent(config: Config, system_prompt: str) -> Agent:
    """Return a Pydantic AI Agent configured for the provider in *config*."""
    if config.model_provider == "anthropic":
        from pydantic_ai.models.anthropic import AnthropicModel
        model = AnthropicModel("claude-haiku-4-5-20251001", api_key=config.anthropic_api_key)
    else:
        from pydantic_ai.models.ollama import OllamaModel
        from pydantic_ai.providers.ollama import OllamaProvider
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        # OllamaProvider expects the OpenAI-compatible base URL (with /v1 suffix)
        if not base_url.endswith("/v1"):
            base_url = base_url + "/v1"
        model = OllamaModel(config.model_name, provider=OllamaProvider(base_url=base_url))
    return Agent(model, system_prompt=system_prompt)
