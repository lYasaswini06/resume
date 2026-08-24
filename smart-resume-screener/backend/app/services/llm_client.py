"""
Thin wrapper around the Anthropic API.

Kept in one place so:
  - the model name / API version is configured once
  - callers (parser.py, matcher.py) don't deal with SDK details directly
  - it's easy to swap providers later if needed
"""

import os
import anthropic

MODEL_NAME = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

_client = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Export it before starting the server, "
                "e.g. `export ANTHROPIC_API_KEY=sk-ant-...`"
            )
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def call_claude(prompt: str, max_tokens: int = 1000, system: str | None = None) -> str:
    """Send a single-turn prompt to Claude and return the text response."""
    client = _get_client()
    kwargs = {
        "model": MODEL_NAME,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)

    text_parts = [block.text for block in response.content if block.type == "text"]
    return "\n".join(text_parts).strip()
