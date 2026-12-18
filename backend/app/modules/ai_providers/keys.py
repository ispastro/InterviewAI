"""Tidying and recognising pasted API keys.

People paste keys with quotes, a ``Bearer`` prefix, or a whole ``.env`` line.
They also paste a key into the wrong provider. Catching that here saves a
round trip and gives a message that says what to do.
"""

import re
from typing import Optional

_ENV_ASSIGNMENT = re.compile(r"^(export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=\s*")

# Prefixes that identify one provider. Plain "sk-" is shared by OpenAI and
# many OpenAI-compatible vendors (DeepSeek, Moonshot, ...), so it decides nothing.
_DISTINCTIVE_PREFIXES = (
    ("sk-ant-", "anthropic"),
    ("sk-or-", "openrouter"),
    ("gsk_", "groq"),
    ("AIza", "gemini"),
)


_DISTINCTIVE_PROVIDERS = {provider for _, provider in _DISTINCTIVE_PREFIXES}


def clean_api_key(raw: str) -> str:
    key = raw.strip()
    key = _ENV_ASSIGNMENT.sub("", key)
    key = key.strip().strip("\"'`").strip()
    if key.lower().startswith("bearer "):
        key = key[len("bearer "):].strip()
    return key


def detect_provider(key: str) -> Optional[str]:
    for prefix, provider in _DISTINCTIVE_PREFIXES:
        if key.startswith(prefix):
            return provider
    return None


def mismatch_hint(provider_id: str, key: str, provider_names: dict[str, str]) -> Optional[str]:
    """A message when the key clearly belongs to a different provider, else None."""
    if provider_id == "openai_compatible":
        return None
    detected = detect_provider(key)
    if detected and detected != provider_id:
        return f"This key looks like it is for {provider_names[detected]}. Choose {provider_names[detected]} instead."
    if provider_id in _DISTINCTIVE_PROVIDERS and detected is None:
        return f"This does not look like a key for {provider_names[provider_id]}."
    return None
