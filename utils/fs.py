from pathlib import Path
from typing import Iterator

def iter_files(root: Path) -> Iterator[Path]:
    for p in root.rglob("*"):
        if p.is_file():
            yield p

def mirror_path(path: Path, out_root: Path) -> Path:
    # Recreate the same relative path under out_root
    # Example: input_root/.../a.json -> out_root/.../a.json
    return out_root / path.relative_to(path.anchor if path.is_absolute() else Path("."))

def write_text_safely(path: Path, text: str, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)
