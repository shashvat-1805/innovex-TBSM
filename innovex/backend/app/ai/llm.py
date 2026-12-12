"""LLM provider abstraction.

Every AI feature in INNOVEX has a deterministic local engine. When an LLM key is configured,
the LLM is asked for the same JSON structure and its answer is validated and merged on top of
the local result. If the LLM is unavailable, slow or returns malformed output, the local result
is used, so features never break.
"""
import hashlib
import json
import logging
import re
from collections import OrderedDict

import httpx

from ..config import get_settings

log = logging.getLogger("innovex.ai")
settings = get_settings()
_cache: "OrderedDict[str, dict]" = OrderedDict()
_CACHE_MAX = 256


def active_provider() -> str:
    p = settings.ai_provider
    if p == "local":
        return "local"
    if p in ("auto", "anthropic") and settings.anthropic_api_key:
        return "anthropic"
    if p in ("auto", "openai") and settings.openai_api_key:
        return "openai"
    return "local"


def provider_info() -> dict:
    p = active_provider()
    model = {"anthropic": settings.anthropic_model, "openai": settings.openai_model}.get(p, "innovex-local-v1")
    return {"provider": p, "model": model, "llm_enabled": p != "local"}


def _extract_json(text: str) -> dict | None:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        data = json.loads(text[start : end + 1])
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def complete_json(system: str, prompt: str, max_tokens: int = 1500) -> dict | None:
    """Return a dict from the configured LLM, or None when no LLM is available / it fails."""
    provider = active_provider()
    if provider == "local":
        return None
    key = hashlib.sha256(f"{provider}|{system}|{prompt}".encode()).hexdigest()
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    sys_full = system + "\nRespond with ONE valid JSON object only. No prose, no markdown."
    try:
        if provider == "anthropic":
            r = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": settings.anthropic_model,
                    "max_tokens": max_tokens,
                    "system": sys_full,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=settings.ai_timeout,
            )
            r.raise_for_status()
            text = "".join(b.get("text", "") for b in r.json().get("content", []))
        else:
            r = httpx.post(
                f"{settings.openai_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json={
                    "model": settings.openai_model,
                    "max_tokens": max_tokens,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": sys_full}, {"role": "user", "content": prompt}],
                },
                timeout=settings.ai_timeout,
            )
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
        data = _extract_json(text)
        if data is None:
            log.warning("LLM returned non-JSON output; falling back to local engine")
            return None
        _cache[key] = data
        if len(_cache) > _CACHE_MAX:
            _cache.popitem(last=False)
        return data
    except Exception as exc:  # network, auth, quota, parsing
        log.warning("LLM call failed (%s); falling back to local engine", exc)
        return None
