import os
import time
from typing import Optional, List

import google.generativeai as genai

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

SYSTEM_PROMPT = """You translate game UI/dialogue text.
Rules:
- Return ONLY the translated text, no explanations.
- Preserve placeholders like {name}, {0}, %s, %d, \\n, \\t exactly.
- Keep text within similar length if possible.
- Respect game tone. Keep names as-is unless they’re clearly common nouns.
"""

class GeminiTranslator:
    def __init__(self, api_key: Optional[str]=None, model: Optional[str]=None):
        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not set. Put it in environment or .env file.")
        genai.configure(api_key=key)
        self.model_name = model or DEFAULT_MODEL
        self.model = genai.GenerativeModel(self.model_name)
    
    def translate(self, text: str, target_lang: str, source_lang: Optional[str]=None, retries: int = 3, backoff: float = 1.5) -> str:
        if not text or text.isspace():
            return text
        prompt = f"""{SYSTEM_PROMPT}

Target language: {target_lang}
Source text:
{text}
"""
        last_err = None
        for i in range(retries):
            try:
                resp = self.model.generate_content(prompt)
                out = resp.text.strip()
                # Best-effort: sometimes model echoes; try to keep only last non-empty line.
                if "\n" in out:
                    lines = [ln for ln in out.splitlines() if ln.strip()]
                    out = lines[-1] if lines else ""
                return out
            except Exception as e:
                last_err = e
                time.sleep(backoff * (i + 1))
        raise RuntimeError(f"Gemini translate failed after {retries} attempts: {last_err}")
    
    def translate_many(self, texts: List[str], target_lang: str) -> List[str]:
        # Simple sequential; can be batched or parallelized later.
        return [self.translate(t, target_lang) for t in texts]
