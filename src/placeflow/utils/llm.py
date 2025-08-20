"""Tiny LLM adapter (provider-agnostic).

Set a provider with `set_llm_provider(func)` where:
    func(system: str|None, prompt: str, model: str, temperature: float) -> str

Use `llm_json(...)` to call the provider and parse strict JSON from its reply.
"""

from __future__ import annotations

import json
from typing import Callable, Optional, Any

# Global provider set at runtime (e.g., by llm_openai.configure_openai_provider)
_LLM_PROVIDER: Optional[Callable[[Optional[str], str, str, float], str]] = None


def set_llm_provider(func: Callable[[Optional[str], str, str, float], str]) -> None:
    """Register the function that actually calls your LLM."""
    global _LLM_PROVIDER
    _LLM_PROVIDER = func


def _best_effort_json(text: str) -> Optional[dict[str, Any]]:
    """Try to parse JSON from LLM text; return None if parsing fails."""
    if not isinstance(text, str) or not text.strip():
        return None

    # 1) direct parse
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass

    # 2) first {...} block
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1 and end > start:
        frag = text[start : end + 1]
        try:
            obj = json.loads(frag)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def llm_json(
    *,
    prompt: str,
    model: str,
    temperature: float = 0.2,
    system: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """Call the configured provider and parse the response as JSON."""
    if _LLM_PROVIDER is None:
        raise RuntimeError(
            "No LLM provider set. Call set_llm_provider(func) first "
            "or run configure_openai_provider() from utils.llm_openai."
        )
    raw = _LLM_PROVIDER(system, prompt, model, temperature)
    return _best_effort_json(raw)
