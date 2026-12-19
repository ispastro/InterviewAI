"""The AI providers a user can bring a key for.

Most vendors speak the OpenAI chat-completions protocol, so one adapter covers
them; Anthropic gets its own adapter on the official SDK. ``openai_compatible``
is the escape hatch for anything else that speaks the protocol (Together,
Fireworks, a self-hosted vLLM or Ollama server, ...).
"""

from dataclasses import dataclass
from typing import Literal, Optional

from app.core.exceptions import ValidationError

WireProtocol = Literal["openai", "anthropic"]


@dataclass(frozen=True)
class ProviderSpec:
    id: str
    name: str
    protocol: WireProtocol
    default_base_url: Optional[str]
    key_url: Optional[str]
    key_prefix: Optional[str] = None
    suggested_models: tuple[str, ...] = ()
    custom_base_url: bool = False
    # Path that proves the key works without spending tokens.
    key_check_path: str = "/models"
    # OpenAI's newer models only accept max_completion_tokens.
    max_tokens_field: str = "max_tokens"
    # Sends stream_options.include_usage, which some compatible servers reject.
    stream_usage: bool = False
    # Accepts response_format {"type": "json_object"}.
    json_mode: bool = False


PROVIDERS: dict[str, ProviderSpec] = {
    spec.id: spec
    for spec in (
        ProviderSpec(
            id="openai",
            name="OpenAI",
            protocol="openai",
            default_base_url="https://api.openai.com/v1",
            key_url="https://platform.openai.com/api-keys",
            key_prefix="sk-",
            max_tokens_field="max_completion_tokens",
            json_mode=True,
            stream_usage=True,
        ),
        ProviderSpec(
            id="anthropic",
            name="Anthropic",
            protocol="anthropic",
            default_base_url="https://api.anthropic.com",
            key_url="https://platform.claude.com/settings/keys",
            key_prefix="sk-ant-",
            suggested_models=("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"),
        ),
        ProviderSpec(
            id="groq",
            name="Groq",
            protocol="openai",
            default_base_url="https://api.groq.com/openai/v1",
            key_url="https://console.groq.com/keys",
            key_prefix="gsk_",
            json_mode=True,
            # Strongest free chat models first; the first one the key offers is preselected.
            suggested_models=("openai/gpt-oss-120b", "llama-3.3-70b-versatile", "openai/gpt-oss-20b"),
        ),
        ProviderSpec(
            id="gemini",
            name="Google Gemini",
            protocol="openai",
            default_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            key_url="https://aistudio.google.com/apikey",
        ),
        ProviderSpec(
            id="openrouter",
            name="OpenRouter",
            protocol="openai",
            default_base_url="https://openrouter.ai/api/v1",
            key_url="https://openrouter.ai/keys",
            key_prefix="sk-or-",
            # OpenRouter's model list is public, so it says nothing about the key.
            key_check_path="/key",
            stream_usage=True,
        ),
        ProviderSpec(
            id="openai_compatible",
            name="Other (OpenAI-compatible)",
            protocol="openai",
            default_base_url=None,
            key_url=None,
            custom_base_url=True,
        ),
    )
}


def get_provider_spec(provider_id: str) -> ProviderSpec:
    spec = PROVIDERS.get(provider_id)
    if spec is None:
        raise ValidationError("Unknown AI provider", f"Choose one of: {', '.join(PROVIDERS)}")
    return spec
