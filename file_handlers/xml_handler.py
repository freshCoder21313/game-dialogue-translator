from typing import Callable, Optional, List, Dict
from lxml import etree

async def process_xml_file(content: str, translator, cache, target_lang: str, key_filter: Callable[[Optional[str]], bool], dry_run: bool) -> str:
    parser = etree.XMLParser(recover=True, remove_blank_text=False)
    root = etree.fromstring(bytes(content, "utf-8"), parser=parser)

    strings_to_translate = []
    elements_to_update = []

    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if elem.text and elem.text.strip() and key_filter(tag):
            strings_to_translate.append(elem.text)
            elements_to_update.append((elem, 'text'))
        if elem.tail and elem.tail.strip() and key_filter(tag):
            strings_to_translate.append(elem.tail)
            elements_to_update.append((elem, 'tail'))

    if not strings_to_translate or dry_run:
        return content

    if cache:
        cached_translations = {s: cache.get(s, target_lang) for s in strings_to_translate}
        strings_to_translate = [s for s in strings_to_translate if cached_translations[s] is None]

    translated_strings = await translator.translate_many(strings_to_translate, target_lang)
    
    translation_map = dict(zip(strings_to_translate, translated_strings))

    if cache:
        for original, translated in translation_map.items():
            cache.put(original, target_lang, translated)

    # Merge cached and newly translated strings
    if cache:
        for i, s in enumerate(strings_to_translate):
            if s in translation_map:
                cached_translations[s] = translation_map[s]
        translation_map = cached_translations

    for (elem, prop), original_string in zip(elements_to_update, strings_to_translate):
        if original_string in translation_map:
            setattr(elem, prop, translation_map[original_string])

    return etree.tostring(root, encoding="unicode")
