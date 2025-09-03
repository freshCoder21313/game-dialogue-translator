from typing import Any, Callable, Optional
import orjson

def _walk_and_translate(obj: Any, translate_fn, target_lang: str, key_filter: Callable[[Optional[str]], bool], cache, dry_run: bool, current_key: Optional[str] = None):
    if isinstance(obj, dict):
        return {k: _walk_and_translate(v, translate_fn, target_lang, key_filter, cache, dry_run, k) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_walk_and_translate(v, translate_fn, target_lang, key_filter, cache, dry_run, current_key) for v in obj]
    if isinstance(obj, str):
        if not key_filter(current_key):
            return obj
        if cache:
            cached = cache.get(obj, target_lang)
            if cached is not None:
                return cached
        if dry_run:
            return obj  # no changes written
        out = translate_fn(obj, target_lang)
        if cache:
            cache.put(obj, target_lang, out)
        return out
    return obj

def process_json_file(content_bytes: bytes, translator, cache, target_lang: str, key_filter, dry_run: bool) -> bytes:
    obj = orjson.loads(content_bytes)
    out_obj = _walk_and_translate(obj, translator.translate, target_lang, key_filter, cache, dry_run)
    return orjson.dumps(out_obj, option=orjson.OPT_INDENT_2 | orjson.OPT_NON_STR_KEYS)
