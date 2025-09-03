from io import StringIO
from typing import Iterable, Optional, List, Dict
import csv

async def process_csv_file(content: str, translator, cache, target_lang: str, cols: Optional[Iterable[int]], dry_run: bool) -> str:
    reader = csv.reader(StringIO(content))
    rows: List[List[str]] = [r for r in reader]

    targets = set(cols) if cols is not None else None
    strings_to_translate = []
    cells_to_update = []

    for r_idx, row in enumerate(rows):
        for c_idx, cell in enumerate(row):
            if cell and (targets is None or c_idx in targets):
                strings_to_translate.append(cell)
                cells_to_update.append((r_idx, c_idx))

    if not strings_to_translate or dry_run:
        return content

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

    for i, (r_idx, c_idx) in enumerate(cells_to_update):
        original_string = rows[r_idx][c_idx]
        if original_string in translation_map:
            rows[r_idx][c_idx] = translation_map[original_string]

    buf = StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerows(rows)
    return buf.getvalue()
