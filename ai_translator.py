import os
import time
import asyncio
from typing import Optional, List, Dict

import google.generativeai as genai

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

SYSTEM_PROMPT = """You translate game UI/dialogue text.
Rules:
- Return ONLY the translated text, no explanations.
- Preserve placeholders like {name}, {0}, %s, %d, \n, \t exactly.
- Keep text within similar length if possible.
- Respect game tone. Keep names as-is unless they’re clearly common nouns.
"""

class RateLimitExhausted(Exception):
    pass

class GeminiTranslator:
    def __init__(self, api_key: Optional[str]=None, model: Optional[str]=None, glossary: Optional[Dict[str, str]] = None, api_keys: Optional[List[str]] = None):
        # Collect API keys from parameters and environment.
        keys: List[str] = []
        if api_keys:
            keys.extend([k for k in api_keys if k])
        else:
            candidates: List[str] = []
            if api_key:
                candidates.append(api_key)
            env_multi = os.getenv("GEMINI_API_KEYS")
            env_single = os.getenv("GEMINI_API_KEY")
            if env_multi:
                candidates.append(env_multi)
            if env_single:
                candidates.append(env_single)
            for blob in candidates:
                for part in str(blob).replace(";", ",").replace("\n", ",").split(","):
                    p = part.strip()
                    if p and p not in keys:
                        keys.append(p)
        if not keys:
            raise RuntimeError("No Gemini API key(s) provided. Set GEMINI_API_KEYS or GEMINI_API_KEY in environment or pass api_keys/api_key.")
        self.api_keys = keys
        self.model_name = model or DEFAULT_MODEL
        self.glossary = glossary
        # Index to rotate keys to distribute load
        self._key_index = 0
    
    def _build_model_for_key(self, key: str):
        # Prefer per-key client if available to avoid global configuration races under concurrency
        client_cls = getattr(genai, "Client", None)
        if client_cls is not None:
            try:
                return genai.GenerativeModel(self.model_name, client=client_cls(api_key=key))
            except Exception:
                # Fallback to global configuration path
                pass
        genai.configure(api_key=key)
        return genai.GenerativeModel(self.model_name)

    def _is_rate_limit_error(self, e: Exception) -> bool:
        msg = str(e).lower()
        if any(t in msg for t in [
            "429",
            "rate limit",
            "too many requests",
            "quota",
            "exceeded",
            "resource exhausted",
        ]):
            return True
        try:
            # Best-effort detection for google/api-core exceptions if available
            from google.api_core import exceptions as gexc  # type: ignore
            if isinstance(e, (gexc.ResourceExhausted, getattr(gexc, "TooManyRequests", tuple()))):
                return True
        except Exception:
            pass
        code = getattr(e, "code", None) or getattr(e, "status", None)
        try:
            if int(code) == 429:
                return True
        except Exception:
            pass
        return False

    def _build_prompt(self, text: str, target_lang: str) -> str:
        prompt = f"""{SYSTEM_PROMPT}\n\nTarget language: {target_lang}
"""
        if self.glossary:
            prompt += "\nGlossary (source -> target):\n"
            for src, dst in self.glossary.items():
                prompt += f"- {src} -> {dst}\n"
        
        prompt += f"\nSource text:\n{text}\n"
        return prompt

    async def translate(self, text: str, target_lang: str, source_lang: Optional[str]=None, retries: int = 3, backoff: float = 1.5) -> str:
        if not text or text.isspace():
            return text

        prompt = self._build_prompt(text, target_lang)

        last_err: Optional[Exception] = None
        saw_rate_limit = False

        num_keys = len(self.api_keys)
        start_idx = self._key_index

        for offset in range(num_keys):
            idx = (start_idx + offset) % num_keys
            key = self.api_keys[idx]
            model = self._build_model_for_key(key)
            for i in range(retries):
                try:
                    resp = await model.generate_content_async(prompt)
                    out = resp.text.strip()
                    # Best-effort: sometimes model echoes; try to keep only last non-empty line.
                    if "\n" in out:
                        lines = [ln for ln in out.splitlines() if ln.strip()]
                        out = lines[-1] if lines else ""
                    # Move pointer so next call starts from the next key to distribute load
                    self._key_index = (idx + 1) % num_keys
                    return out
                except Exception as e:
                    last_err = e
                    if self._is_rate_limit_error(e):
                        saw_rate_limit = True
                        # Try the next API key immediately
                        break
                    await asyncio.sleep(backoff * (i + 1))

        if saw_rate_limit:
            raise RateLimitExhausted(f"Rate limit/quota exhausted across all configured Gemini API keys. Last error: {last_err}")
        raise RuntimeError(f"Gemini translate failed after trying {num_keys} key(s): {last_err}")
    
    async def translate_many(self, texts: List[str], target_lang: str) -> List[str]:
        tasks = [self.translate(t, target_lang) for t in texts]
        return await asyncio.gather(*tasks)
