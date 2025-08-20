"""OpenAI provider for placeflow.utils.llm.

Usage:
    from placeflow.utils.llm_openai import configure_openai_provider
    configure_openai_provider()  # reads OPENAI_API_KEY and optional LLM_MODEL envs
"""

from __future__ import annotations

import os
from typing import Optional

from openai import OpenAI  # pip install openai
from .logger import get_logger

log = get_logger(__name__)


def configure_openai_provider(
    api_key: Optional[str] = None,
    default_model: Optional[str] = None,
    default_temperature: float = 0.2,
) -> None:
    """
    Configure the global LLM provider to use OpenAI Chat Completions with JSON mode.

    Params:
        api_key: override API key (else reads OPENAI_API_KEY env)
        default_model: fallback model if a node doesn't specify one (env LLM_MODEL or "gpt-4o-mini")
        default_temperature: fallback temperature if a node passes None

    Raises:
        RuntimeError if no API key is available.
    """
    # 🔁 Lazy import avoids early import-order issues
    from .llm import set_llm_provider

    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set and no api_key was provided.")

    client = OpenAI(api_key=key)
    model_name = default_model or os.getenv("LLM_MODEL", "gpt-4o-mini")

    def _provider(system: Optional[str], prompt: str, model: str, temperature: float) -> str:
        used_model = model or model_name
        used_temp = default_temperature if temperature is None else float(temperature)

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        resp = client.chat.completions.create(
            model=used_model,
            messages=messages,
            temperature=used_temp,
            response_format={"type": "json_object"},  # ask for strict JSON
        )
        return resp.choices[0].message.content or ""

    set_llm_provider(_provider)
    log.info("OpenAI provider configured", extra={"node": "llm_openai", "model": model_name})
