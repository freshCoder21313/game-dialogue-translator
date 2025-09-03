"""
Handler for Ruby Marshal files (.rvdata2, .rxdata, etc.).
Depends on the 'rmarshal' library, which may not be available on all systems.
The handler is designed to fail gracefully if rmarshal is not installed.
"""

from typing import Any, Callable, Optional, List, Dict

try:
    import rmarshal
except ImportError:
    rmarshal = None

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
    if rmarshal is None:
        raise NotImplementedError("The 'rmarshal' library is not installed. Cannot process Ruby Marshal files.")

    unmarshalled_obj = rmarshal.load(content_bytes)
    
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
    
    return rmarshal.dump(translated_obj)