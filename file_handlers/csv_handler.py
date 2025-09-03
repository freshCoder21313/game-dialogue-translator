from io import StringIO
from typing import Iterable, Optional, List
import csv

def process_csv_file(content: str, translator, cache, target_lang: str, cols: Optional[Iterable[int]], dry_run: bool) -> str:
    # Read loosely with excel dialect
    reader = csv.reader(StringIO(content))
    rows: List[List[str]] = [r for r in reader]

    targets = set(cols) if cols is not None else None

    for r_idx, row in enumerate(rows):
        for c_idx, cell in enumerate(row):
            if cell and (targets is None or c_idx in targets):
                if cache:
                    cached = cache.get(cell, target_lang)
                else:
                    cached = None
                if cached is not None:
                    row[c_idx] = cached
                elif not dry_run:
                    row[c_idx] = translator.translate(cell, target_lang)
                    if cache:
                        cache.put(cell, target_lang, row[c_idx])
    buf = StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerows(rows)
    return buf.getvalue()
