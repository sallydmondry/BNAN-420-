"""Optional Claude access for language tasks. Off unless an API key is present.

TrueOffer runs fully offline. ``generate()`` returns ``None`` whenever Claude is not enabled
(``LLM_MODE=off`` or no ``ANTHROPIC_API_KEY``), when the call fails, or when the model declines.
Every caller treats ``None`` as "use the local engine", so the product never depends on the network.

Claude is only ever asked to extract fields or to *explain* numbers it is handed; all arithmetic stays
in Python, and generated text is checked by ``core.guards`` before it is shown.
"""

from __future__ import annotations

import asyncio
from typing import Optional

from backend.core.config import get_settings


def claude_enabled() -> bool:
    """True only when LLM_MODE allows it and a key is configured."""
    return get_settings().claude_enabled


async def generate(
    system_prompt: str, user_content: str, max_tokens: int = 2000, timeout_s: float = 30.0
) -> Optional[str]:
    """Ask Claude for text with the calling agent's own system prompt (its ``prompt.md``).

    Returns the response text, or ``None`` if Claude is disabled or anything goes wrong.
    """
    if not claude_enabled():
        return None
    try:
        import anthropic  # imported lazily so local mode never touches the SDK
    except ImportError:
        return None
    try:
        client = anthropic.AsyncAnthropic(timeout=timeout_s, max_retries=1)
        resp = await asyncio.wait_for(
            client.beta.messages.create(
                model=get_settings().anthropic_model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_content}],
                output_config={"effort": "low"},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            ),
            timeout=timeout_s + 5,
        )
    except (TimeoutError, anthropic.APIError, TypeError, ValueError):
        return None
    if getattr(resp, "stop_reason", None) == "refusal":
        return None
    text = "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text").strip()
    return text or None
