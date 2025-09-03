import argparse
import os
import re
import sys
from pathlib import Path
from typing import Iterable, Optional, Dict, Any

from dotenv import load_dotenv
from tqdm import tqdm
from colorama import Fore, Style

from ai_translator import GeminiTranslator
from utils.fs import iter_files, write_text_safely, mirror_path
from utils.cache import TranslationCache
from utils.detect_encoding import read_text_file

from file_handlers.json_handler import process_json_file
from file_handlers.xml_handler import process_xml_file
from file_handlers.csv_handler import process_csv_file
from file_handlers.txt_handler import process_txt_file

SUPPORTED_FORMATS = {"json", "xml", "csv", "txt"}

def infer_format(path: Path) -> Optional[str]:
    ext = path.suffix.lower().lstrip('.')
    return ext if ext in SUPPORTED_FORMATS else None

def should_process_key(key: Optional[str], mode: str, include_re: Optional[re.Pattern], exclude_re: Optional[re.Pattern]) -> bool:
    if mode == "all":
        return True
    # mode == dialog
    if key is None:
        return True
    if exclude_re and exclude_re.search(key):
        return False
    if include_re:
        return bool(include_re.search(key))
    # Default heuristic: common dialogue-ish keys
    return key.lower() in {"name", "title", "dialog", "dialogue", "text", "message", "choice", "subtitle"}

def process_file(path: Path, out_root: Path, translator: GeminiTranslator, cache: Optional[TranslationCache],
                 target_lang: str, fmt: str, mode: str, include_re: Optional[re.Pattern],
                 exclude_re: Optional[re.Pattern], csv_cols: Optional[Iterable[int]], dry_run: bool) -> None:
    out_path = mirror_path(path, out_root)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "json":
        content = path.read_bytes()
        result_bytes = process_json_file(content, translator, cache, target_lang, lambda k: should_process_key(k, mode, include_re, exclude_re), dry_run)
        if not dry_run:
            out_path.write_bytes(result_bytes)
    elif fmt == "xml":
        content = path.read_text(encoding="utf-8", errors="ignore")
        result_text = process_xml_file(content, translator, cache, target_lang, lambda k: should_process_key(k, mode, include_re, exclude_re), dry_run)
        if not dry_run:
            write_text_safely(out_path, result_text)
    elif fmt == "csv":
        content = path.read_text(encoding="utf-8", errors="ignore")
        result_text = process_csv_file(content, translator, cache, target_lang, csv_cols, dry_run)
        if not dry_run:
            write_text_safely(out_path, result_text)
    elif fmt == "txt":
        encoding, text = read_text_file(path)
        result_text = process_txt_file(text, translator, cache, target_lang, dry_run)
        if not dry_run:
            write_text_safely(out_path, result_text)
    else:
        raise ValueError(f"Unsupported format: {fmt}")

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Translate game dialogues with Gemini while preserving file structure.")
    p.add_argument("--input", required=True, help="Input folder (e.g., game root or extracted APK folder)")
    p.add_argument("--output", default="./translated_output", help="Output root folder (mirrors input structure)")
    p.add_argument("--lang", required=True, help="Target language code (e.g., vi, en, ja)")
    p.add_argument("--format", default="auto", choices=["auto", "json", "xml", "csv", "txt"], help="Force a format or auto-detect by extension")
    p.add_argument("--mode", default="all", choices=["all", "dialog"], help="Translate all strings or only probable dialogue keys")
    p.add_argument("--include-keys", default=None, help="Regex of key names to include (json/xml)")
    p.add_argument("--exclude-keys", default=None, help="Regex of key names to exclude (json/xml)")
    p.add_argument("--csv-cols", default=None, help="Comma-separated 0-based column indexes to translate (CSV)")
    p.add_argument("--dry-run", action="store_true", help="Plan only, do not write output files")
    p.add_argument("--no-cache", action="store_true", help="Disable translation cache")
    return p.parse_args()

def main() -> int:
    load_dotenv()
    args = parse_args()

    in_root = Path(args.input).resolve()
    out_root = Path(args.output).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    include_re = re.compile(args.include_keys) if args.include_keys else None
    exclude_re = re.compile(args.exclude_keys) if args.exclude_keys else None
    csv_cols = [int(i.strip()) for i in args.csv_cols.split(",")] if args.csv_cols else None

    use_cache = not args.no_cache
    cache = TranslationCache(out_root / "translation_cache.sqlite3") if use_cache else None

    translator = GeminiTranslator()

    files = list(iter_files(in_root))
    if not files:
        print(f"{Fore.YELLOW}No files found under {in_root}{Style.RESET_ALL}")
        return 0

    print(f"{Fore.CYAN}Discovered {len(files)} files. Starting...{Style.RESET_ALL}")
    for path in tqdm(files, unit="file"):
        fmt = args.format if args.format != "auto" else infer_format(path)
        if not fmt:
            continue  # skip unsupported
        try:
            process_file(path, out_root, translator, cache, args.lang, fmt, args.mode, include_re, exclude_re, csv_cols, args.dry_run)
        except Exception as e:
            print(f"{Fore.RED}Failed to process {path}: {e}{Style.RESET_ALL}")

    if cache:
        cache.close()
    print(f"{Fore.GREEN}Done. Output at: {out_root}{Style.RESET_ALL}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
