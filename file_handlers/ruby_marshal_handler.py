"""
Handler for Ruby Marshal files (.rvdata2, .rxdata, etc.).
Supports either 'rmarshal' (C extension) or 'ruby-marshal' (pure Python).
If neither is installed, this handler raises NotImplementedError on import so the app can disable these formats gracefully.
"""

from typing import Any, Callable, Optional, List, Dict
from io import BytesIO

# Try multiple backends: 'rmarshal' (C extension) and 'ruby-marshal' (pure Python, import name 'ruby_marshal').
_rm = None
_backend = None
try:
    import rmarshal as _rm  # type: ignore
    _backend = "rmarshal"
except ImportError:
    try:
        import ruby_marshal as _rm  # type: ignore
        _backend = "ruby_marshal"
    except ImportError:
        _rm = None
        _backend = None

# If the optional dependency is missing, raise at import time so callers can disable this handler cleanly.
if _rm is None:
    raise NotImplementedError("Ruby Marshal support disabled: install either 'rmarshal' or 'ruby-marshal'.")

# Compatibility wrappers

def _ruby_load(data: bytes):
    # Try function variants: load(data), load(fileobj), loads(data)
    if hasattr(_rm, "load"):
        try:
            return _rm.load(data)  # type: ignore[attr-defined]
        except Exception:
            # Some impls expect a file-like
            return _rm.load(BytesIO(data))  # type: ignore[attr-defined]
    if hasattr(_rm, "loads"):
        return _rm.loads(data)  # type: ignore[attr-defined]
    raise NotImplementedError("Ruby Marshal backend lacks load/loads")


def _ruby_dump(obj: Any) -> bytes:
    # Try function variants: dump(obj) -> bytes, dump(obj, fileobj), dumps(obj)
    if hasattr(_rm, "dump"):
        try:
            out = _rm.dump(obj)  # type: ignore[attr-defined]
            # If returns bytes directly
            if isinstance(out, (bytes, bytearray)):
                return bytes(out)
            # Some implementations return None and write into provided buffer
        except TypeError:
            pass
        # Try writing to buffer
        buf = BytesIO()
        try:
            _rm.dump(obj, buf)  # type: ignore[attr-defined]
            return buf.getvalue()
        except Exception:
            pass
    if hasattr(_rm, "dumps"):
        return _rm.dumps(obj)  # type: ignore[attr-defined]
    raise NotImplementedError("Ruby Marshal backend lacks dump/dumps")

async def _walk_and_replace_ruby(obj: Any, translation_map: Dict[str, str]) -> Any:
    if isinstance(obj, str):
        return translation_map.get(obj, obj)
    if isinstance(obj, list):
        return [await _walk_and_replace_ruby(v, translation_map) for v in obj]
    if isinstance(obj, dict):
        return {k: await _walk_and_replace_ruby(v, translation_map) for k, v in obj.items()}
    
    if hasattr(obj, '__dict__'):
        for attr, value in obj.__dict__.items():
            setattr(obj, attr, await _walk_and_replace_ruby(value, translation_map))

    return obj

def _collect_strings_ruby(obj: Any, strings: List[str]):
    if isinstance(obj, str):
        strings.append(obj)
    elif isinstance(obj, list):
        for v in obj:
            _collect_strings_ruby(v, strings)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _collect_strings_ruby(v, strings)
    
    if hasattr(obj, '__dict__'):
        for attr, value in obj.__dict__.items():
            _collect_strings_ruby(value, strings)

async def process_ruby_marshal_file(content_bytes: bytes, translator: Any, cache: Optional[Any], target_lang: str, dry_run: bool) -> bytes:
    unmarshalled_obj = _ruby_load(content_bytes)
    
    strings_to_translate = []
    _collect_strings_ruby(unmarshalled_obj, strings_to_translate)
    
    if not strings_to_translate or dry_run:
        return content_bytes

    if cache:
        cached_translations = {s: cache.get(s, target_lang) for s in strings_to_translate}
        strings_to_translate_filtered = [s for s in strings_to_translate if cached_translations[s] is None]
    else:
        strings_to_translate_filtered = strings_to_translate

    translated_strings = await translator.translate_many(strings_to_translate_filtered, target_lang)
    
    translation_map = dict(zip(strings_to_translate_filtered, translated_strings))

    if cache:
        for original, translated in translation_map.items():
            cache.put(original, target_lang, translated)
        # Merge cached and newly translated strings
        for s in strings_to_translate:
            if s not in translation_map:
                translation_map[s] = cached_translations[s]

    translated_obj = await _walk_and_replace_ruby(unmarshalled_obj, translation_map)
    
    return _ruby_dump(translated_obj)