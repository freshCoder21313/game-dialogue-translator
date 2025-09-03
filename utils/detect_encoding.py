from pathlib import Path
from typing import Tuple
import chardet

def read_text_file(path: Path) -> Tuple[str, str]:
    data = path.read_bytes()
    det = chardet.detect(data) or {}
    enc = det.get("encoding") or "utf-8"
    try:
        text = data.decode(enc, errors="strict")
    except Exception:
        enc = "utf-8"
        text = data.decode(enc, errors="ignore")
    return enc, text
