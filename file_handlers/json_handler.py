from typing import Any, Callable, Optional, List, Dict
import orjson

async def _walk_and_replace(obj: Any, translation_map: Dict[str, str], key_filter: Callable[[Optional[str]], bool], current_key: Optional[str] = None) -> Any:
    if isinstance(obj, dict):
        return {k: await _walk_and_replace(v, translation_map, key_filter, k) for k, v in obj.items()}
    if isinstance(obj, list):
        return [await _walk_and_replace(v, translation_map, key_filter, current_key) for v in obj]
    if isinstance(obj, str):
        if key_filter(current_key):
            return translation_map.get(obj, obj)
    return obj

def _collect_strings(obj: Any, key_filter: Callable[[Optional[str]], bool], strings: List[str], current_key: Optional[str] = None):
    if isinstance(obj, dict):
        for k, v in obj.items():
            _collect_strings(v, key_filter, strings, k)
    elif isinstance(obj, list):
        for v in obj:
            _collect_strings(v, key_filter, strings, current_key)
    elif isinstance(obj, str):
        if key_filter(current_key):
            strings.append(obj)

async def process_json_file(content_bytes: bytes, translator, cache, target_lang: str, key_filter, dry_run: bool) -> bytes:
    obj = orjson.loads(content_bytes)
    
    strings_to_translate = []
    if cache:
        strings_to_translate = [s for s in strings_to_translate if cache.get(s, target_lang) is None]

    _collect_strings(obj, key_filter, strings_to_translate)
    
    if not strings_to_translate or dry_run:
        return content_bytes

    translated_strings = await translator.translate_many(strings_to_translate, target_lang)
    
    translation_map = dict(zip(strings_to_translate, translated_strings))

    if cache:
        for original, translated in translation_map.items():
            cache.put(original, target_lang, translated)

    out_obj = await _walk_and_replace(obj, translation_map, key_filter)
    
    return orjson.dumps(out_obj, option=orjson.OPT_INDENT_2 | orjson.OPT_NON_STR_KEYS)
