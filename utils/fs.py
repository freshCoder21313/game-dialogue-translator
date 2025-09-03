from pathlib import Path
from typing import Iterator

def iter_files(root: Path) -> Iterator[Path]:
    for p in root.rglob("*"):
        if p.is_file():
            yield p

def mirror_path(path: Path, in_root: Path, out_root: Path) -> Path:
    """
    Recreates the same relative path of a file from an input root to an output root.
    Example: mirror_path(Path("/in/a/b.txt"), Path("/in"), Path("/out")) -> Path("/out/a/b.txt")
    """
    relative_p = path.relative_to(in_root)
    return out_root / relative_p

def write_text_safely(path: Path, text: str, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)