"""Anthropic Claude AI provider adapter (pending langchain-anthropic dependency review)."""
from app.ai.providers import LLMResult


class AnthropicProviderAdapter:
    def __init__(self, api_key: str, model_name: str = "claude-3-5-sonnet-latest") -> None:
        self.api_key = api_key
        self.model_name = model_name

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResult:
        return LLMResult(text=f"[anthropic-stub] {user_prompt[:120]}", provider="anthropic", model=self.model_name)
