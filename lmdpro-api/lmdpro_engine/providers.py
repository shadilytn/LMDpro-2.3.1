"""Multi-provider free agentic AI router for LMDpro.

Supports zero-lock-in routing across free-tier and open-weight providers:
1. Google Gemini API (AI Studio free tier via GEMINI_API_KEY)
2. Groq (fast OpenAI-compatible inference via GROQ_API_KEY)
3. OpenRouter (:free model fallback chain via OPENROUTER_API_KEY)
4. Cloudflare Workers AI (CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN)
5. Ollama (local offline open-weight models via OLLAMA_BASE_URL)
6. Deterministic local academic engine fallback (works with zero API keys)
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx


@dataclass
class ProviderResult:
    text: str
    provider: str
    model: str
    used_fallback: bool = False
    raw: Optional[Dict[str, Any]] = field(default=None, repr=False)


def _clean_json_text(text: str) -> str:
    stripped = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", stripped)
    if fence:
        return fence.group(1).strip()
    return stripped


class FreeAgenticAIRouter:
    """Routes LLM prompts across configured free/open-source AI APIs with automatic fallback."""

    DEFAULT_OPENROUTER_FREE_MODELS = [
        "openrouter/free",
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "nvidia/nemotron-3.5-lightning:free",
        "z-ai/glm-5.3:free",
    ]

    def __init__(self, timeout: float = 45.0):
        self.timeout = timeout
        self.preferred_order = [
            p.strip().lower()
            for p in os.getenv(
                "LMDPRO_AI_ORDER",
                "groq,gemini,openrouter,cloudflare,ollama",
            ).split(",")
            if p.strip()
        ]

    def available_providers(self) -> List[Dict[str, Any]]:
        status: List[Dict[str, Any]] = [
            {
                "id": "gemini",
                "name": "Google Gemini API (AI Studio)",
                "free_tier": True,
                "configured": bool(os.getenv("GEMINI_API_KEY")),
                "default_model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            },
            {
                "id": "groq",
                "name": "Groq Cloud (OpenAI-compatible)",
                "free_tier": True,
                "configured": bool(os.getenv("GROQ_API_KEY")),
                "default_model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            },
            {
                "id": "openrouter",
                "name": "OpenRouter (:free model router)",
                "free_tier": True,
                "configured": bool(os.getenv("OPENROUTER_API_KEY")),
                "default_model": os.getenv(
                    "OPENROUTER_MODEL", self.DEFAULT_OPENROUTER_FREE_MODELS[0]
                ),
            },
            {
                "id": "cloudflare",
                "name": "Cloudflare Workers AI",
                "free_tier": True,
                "configured": bool(
                    os.getenv("CLOUDFLARE_API_TOKEN")
                    and os.getenv("CLOUDFLARE_ACCOUNT_ID")
                ),
                "default_model": os.getenv(
                    "CLOUDFLARE_AI_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
                ),
            },
            {
                "id": "ollama",
                "name": "Ollama (Local Open Weights)",
                "free_tier": True,
                "configured": bool(os.getenv("OLLAMA_BASE_URL")),
                "default_model": os.getenv("OLLAMA_MODEL", "llama3.2"),
            },
        ]
        return status

    def _call_openai_compat(
        self,
        url: str,
        api_key: str,
        model: str,
        prompt: str,
        system: Optional[str],
        json_mode: bool,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": 0.3,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        return data["choices"][0]["message"]["content"]

    def _call_gemini(
        self, prompt: str, system: Optional[str], json_mode: bool
    ) -> ProviderResult:
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not set")
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        body: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=body)
            resp.raise_for_status()
            data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return ProviderResult(text=text, provider="gemini", model=model, raw=data)

    def _call_groq(
        self, prompt: str, system: Optional[str], json_mode: bool
    ) -> ProviderResult:
        api_key = os.getenv("GROQ_API_KEY", "")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY not set")
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        text = self._call_openai_compat(
            "https://api.groq.com/openai/v1/chat/completions",
            api_key,
            model,
            prompt,
            system,
            json_mode,
        )
        return ProviderResult(text=text, provider="groq", model=model)

    def _call_openrouter(
        self, prompt: str, system: Optional[str], json_mode: bool
    ) -> ProviderResult:
        api_key = os.getenv("OPENROUTER_API_KEY", "")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY not set")
        preferred = os.getenv("OPENROUTER_MODEL")
        chain = (
            [preferred] + [m for m in self.DEFAULT_OPENROUTER_FREE_MODELS if m != preferred]
            if preferred
            else self.DEFAULT_OPENROUTER_FREE_MODELS
        )
        last_err: Optional[Exception] = None
        for model in chain:
            try:
                text = self._call_openai_compat(
                    "https://openrouter.ai/api/v1/chat/completions",
                    api_key,
                    model,
                    prompt,
                    system,
                    json_mode,
                    extra_headers={
                        "HTTP-Referer": os.getenv("LMDPRO_PUBLIC_URL", "https://lmdpro.app"),
                        "X-Title": "LMDpro Open-Source eLearning Engine",
                    },
                )
                return ProviderResult(text=text, provider="openrouter", model=model)
            except Exception as exc:
                last_err = exc
        raise RuntimeError(f"All OpenRouter free models failed: {last_err}")

    def _call_cloudflare(
        self, prompt: str, system: Optional[str], json_mode: bool
    ) -> ProviderResult:
        token = os.getenv("CLOUDFLARE_API_TOKEN", "")
        account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "")
        if not token or not account_id:
            raise RuntimeError("CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID not set")
        model = os.getenv(
            "CLOUDFLARE_AI_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
        )
        url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                json={"messages": messages},
            )
            resp.raise_for_status()
            data = resp.json()
        text = data["result"]["response"]
        return ProviderResult(text=text, provider="cloudflare", model=model, raw=data)

    def _call_ollama(
        self, prompt: str, system: Optional[str], json_mode: bool
    ) -> ProviderResult:
        base = os.getenv("OLLAMA_BASE_URL", "").rstrip("/")
        if not base:
            raise RuntimeError("OLLAMA_BASE_URL not set")
        model = os.getenv("OLLAMA_MODEL", "llama3.2")
        payload: Dict[str, Any] = {
            "model": model,
            "prompt": f"{system}\n\n{prompt}" if system else prompt,
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{base}/api/generate", json=payload)
            resp.raise_for_status()
            data = resp.json()
        return ProviderResult(
            text=data.get("response", ""), provider="ollama", model=model, raw=data
        )

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        json_mode: bool = False,
        preferred_provider: Optional[str] = None,
    ) -> Optional[ProviderResult]:
        """Try configured free/open-source providers in order; return None if none succeed."""
        dispatch = {
            "gemini": self._call_gemini,
            "groq": self._call_groq,
            "openrouter": self._call_openrouter,
            "cloudflare": self._call_cloudflare,
            "ollama": self._call_ollama,
        }
        order = list(self.preferred_order)
        if preferred_provider and preferred_provider in dispatch:
            order = [preferred_provider] + [p for p in order if p != preferred_provider]

        configured_ids = {p["id"] for p in self.available_providers() if p["configured"]}
        for pid in order:
            if pid not in configured_ids or pid not in dispatch:
                continue
            try:
                return dispatch[pid](prompt, system, json_mode)
            except Exception:
                continue
        return None

    def generate_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        preferred_provider: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        res = self.generate(
            prompt=prompt,
            system=system,
            json_mode=True,
            preferred_provider=preferred_provider,
        )
        if not res:
            return None
        try:
            return json.loads(_clean_json_text(res.text))
        except Exception:
            return None
