from typing import Callable, Optional
from lxml import etree

def process_xml_file(content: str, translator, cache, target_lang: str, key_filter: Callable[[Optional[str]], bool], dry_run: bool) -> str:
    parser = etree.XMLParser(recover=True, remove_blank_text=False)
    root = etree.fromstring(bytes(content, "utf-8"), parser=parser)

    # Translate element text and tail if they pass key_filter by tag name
    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if elem.text and elem.text.strip() and key_filter(tag):
            src = elem.text
            if cache:
                cached = cache.get(src, target_lang)
            else:
                cached = None
            if cached is not None:
                elem.text = cached
            elif not dry_run:
                elem.text = translator.translate(src, target_lang)
                if cache:
                    cache.put(src, target_lang, elem.text)
        if elem.tail and elem.tail.strip() and key_filter(tag):
            src = elem.tail
            if cache:
                cached = cache.get(src, target_lang)
            else:
                cached = None
            if cached is not None:
                elem.tail = cached
            elif not dry_run:
                elem.tail = translator.translate(src, target_lang)
                if cache:
                    cache.put(src, target_lang, elem.tail)
    return etree.tostring(root, encoding="unicode")
