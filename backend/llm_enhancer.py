"""Optional Gemini / OpenAI deep-analysis enhancer for DarkGuard AI."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from backend.config import settings
from backend.schemas import Finding, LlmSummary

SYSTEM_PROMPT = """You are DarkGuard AI, an ethical UX auditor specializing in dark pattern detection
(EU DSA Art. 25, FTC Click-to-Cancel, GDPR, India CCPA 2023).
Analyze the provided UX copy and heuristic findings. Return ONLY valid JSON with this schema:
{
  "executive_summary": "2-3 crisp sentences summarizing manipulation risk and user impact.",
  "overall_rewrite": "A clean, transparent, user-respecting rewrite of the provided copy.",
  "additional_notes": ["Up to 4 short, specific bullets about subtle manipulative nuances or compliance risks."]
}"""


def _resolve_provider(requested: str, client_key: str | None) -> tuple[str | None, str | None, str | None]:
    """Return (provider, api_key, model) or (None, None, None) if unavailable."""
    usable_client_key = client_key.strip() if (client_key and settings.allow_client_api_keys) else ""

    if requested == "none":
        return None, None, None

    if requested == "gemini":
        key = usable_client_key or settings.gemini_api_key
        return ("gemini", key, settings.gemini_model) if key else (None, None, None)

    if requested == "openai":
        key = usable_client_key or settings.openai_api_key
        return ("openai", key, settings.openai_model) if key else (None, None, None)

    # Auto mode: check prefix hint for client key, then server env vars
    if usable_client_key:
        if usable_client_key.startswith("sk-"):
            return "openai", usable_client_key, settings.openai_model
        return "gemini", usable_client_key, settings.gemini_model

    if settings.gemini_api_key:
        return "gemini", settings.gemini_api_key, settings.gemini_model
    if settings.openai_api_key:
        return "openai", settings.openai_api_key, settings.openai_model

    return None, None, None


def _extract_json_block(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        brace = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if brace:
            cleaned = brace.group(1)
    return json.loads(cleaned)


def _build_user_prompt(text: str, findings: list[Finding]) -> str:
    excerpt = text[:6000]
    compact_findings = [
        {"category": f.category_name, "severity": f.severity, "snippet": f.matched_text}
        for f in findings[:15]
    ]
    return (
        f"Heuristic Findings:\n{json.dumps(compact_findings, ensure_ascii=False)}\n\n"
        f"Analyzed UX Text:\n\"\"\"\n{excerpt}\n\"\"\""
    )


async def _call_gemini(api_key: str, model: str, user_prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.25,
            "responseMimeType": "application/json",
        },
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(url, params={"key": api_key}, json=payload)
        resp.raise_for_status()
        data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


async def _call_openai(api_key: str, model: str, user_prompt: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.25,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    return data["choices"][0]["message"]["content"]


async def enhance_with_llm(
    text: str,
    findings: list[Finding],
    requested_provider: str = "auto",
    client_api_key: str | None = None,
) -> LlmSummary:
    """Enhance a heuristic scan with Gemini or OpenAI when configured."""
    provider, api_key, model = _resolve_provider(requested_provider, client_api_key)
    if not provider or not api_key or not model:
        return LlmSummary(
            used=False,
            error="No LLM API key configured. Heuristic engine completed the scan offline.",
        )

    user_prompt = _build_user_prompt(text, findings)
    try:
        if provider == "gemini":
            raw = await _call_gemini(api_key, model, user_prompt)
        else:
            raw = await _call_openai(api_key, model, user_prompt)

        parsed = _extract_json_block(raw)
        notes = parsed.get("additional_notes", [])
        if not isinstance(notes, list):
            notes = [str(notes)]

        return LlmSummary(
            used=True,
            provider=provider,
            model=model,
            executive_summary=str(parsed.get("executive_summary", "")).strip() or None,
            overall_rewrite=str(parsed.get("overall_rewrite", "")).strip() or None,
            additional_notes=[str(n).strip() for n in notes[:5] if str(n).strip()],
        )
    except Exception as exc:  # pragma: no cover - network dependent
        return LlmSummary(
            used=False,
            provider=provider,
            model=model,
            error=f"LLM enhancement unavailable ({exc.__class__.__name__}). Showing heuristic results.",
        )
