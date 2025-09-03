import argparse
import os
import re
import sys
import asyncio
import orjson
import yaml
from pathlib import Path
from typing import Iterable, Optional, Dict, Any

from dotenv import load_dotenv
from tqdm import tqdm
from colorama import Fore, Style

from ai_translator import GeminiTranslator, RateLimitExhausted
from utils.fs import iter_files, write_text_safely, mirror_path
from utils.cache import TranslationCache
from utils.detect_encoding import read_text_file

from file_handlers.json_handler import process_json_file
from file_handlers.xml_handler import process_xml_file
from file_handlers.csv_handler import process_csv_file
from file_handlers.txt_handler import process_txt_file
from file_handlers.yaml_handler import process_yaml_file

# --- Graceful handler import ---
SUPPORTED_FORMATS = {"json", "xml", "csv", "txt", "yaml", "yml"}
RUBY_FORMATS = {"rvdata2", "rxdata", "rpgsave"}

try:
    from file_handlers.ruby_marshal_handler import process_ruby_marshal_file
    SUPPORTED_FORMATS.update(RUBY_FORMATS)
    ruby_handler_available = True
except (ImportError, NotImplementedError):
    process_ruby_marshal_file = None
    ruby_handler_available = False
# -----------------------------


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

async def process_file(path: Path, relative_base: Path, out_root: Path, translator: GeminiTranslator, cache: Optional[TranslationCache],
                 target_lang: str, fmt: str, mode: str, include_re: Optional[re.Pattern],
                 exclude_re: Optional[re.Pattern], csv_cols: Optional[Iterable[int]], dry_run: bool) -> None:
    out_path = mirror_path(path, relative_base, out_root)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "json":
        content = path.read_bytes()
        result_bytes = await process_json_file(content, translator, cache, target_lang, lambda k: should_process_key(k, mode, include_re, exclude_re), dry_run)
        if not dry_run:
            out_path.write_bytes(result_bytes)
    elif fmt == "xml":
        content = path.read_text(encoding="utf-8", errors="ignore")
        result_text = await process_xml_file(content, translator, cache, target_lang, lambda k: should_process_key(k, mode, include_re, exclude_re), dry_run)
        if not dry_run:
            write_text_safely(out_path, result_text)
    elif fmt == "csv":
        content = path.read_text(encoding="utf-8", errors="ignore")
        result_text = await process_csv_file(content, translator, cache, target_lang, csv_cols, dry_run)
        if not dry_run:
            write_text_safely(out_path, result_text)
    elif fmt == "txt":
        encoding, text = read_text_file(path)
        result_text = await process_txt_file(text, translator, cache, target_lang, dry_run)
        if not dry_run:
            write_text_safely(out_path, result_text)
    elif fmt in RUBY_FORMATS:
        if not ruby_handler_available or process_ruby_marshal_file is None:
            print(f"{Fore.YELLOW}Skipping {path.name}: Ruby Marshal handler not available (missing 'rmarshal' library).{Style.RESET_ALL}")
            return
        content = path.read_bytes()
        result_bytes = await process_ruby_marshal_file(content, translator, cache, target_lang, dry_run)
        if not dry_run:
            out_path.write_bytes(result_bytes)
    elif fmt in {"yaml", "yml"}:
        content = path.read_bytes()
        result_bytes = await process_yaml_file(content, translator, cache, target_lang, dry_run)
        if not dry_run:
            out_path.write_bytes(result_bytes)
    else:
        # This case should ideally not be reached if infer_format is correct
        print(f"{Fore.YELLOW}Skipping {path.name}: Unsupported format '{fmt}'.{Style.RESET_ALL}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Translate game dialogues with Gemini while preserving file structure.")
    p.add_argument("--input", required=True, help="Input folder (e.g., game root or extracted APK folder)")
    p.add_argument("--output", default="./translated_output", help="Output root folder (mirrors input structure)")
    p.add_argument("--lang", required=True, help="Target language code (e.g., vi, en, ja)")
    p.add_argument("--format", default="auto", choices=["auto"] + sorted(list(SUPPORTED_FORMATS)), help="Force a format or auto-detect by extension")
    p.add_argument("--mode", default="all", choices=["all", "dialog"], help="Translate all strings or only probable dialogue keys")
    p.add_argument("--include-keys", default=None, help="Regex of key names to include (json/xml)")
    p.add_argument("--exclude-keys", default=None, help="Regex of key names to exclude (json/xml)")
    p.add_argument("--csv-cols", default=None, help="Comma-separated 0-based column indexes to translate (CSV)")
    p.add_argument("--dry-run", action="store_true", help="Plan only, do not write output files")
    p.add_argument("--no-cache", action="store_true", help="Disable translation cache")
    p.add_argument("--glossary", default=None, help="Path to a JSON or YAML glossary file.")
    return p.parse_args()

async def main() -> int:
    load_dotenv()
    args = parse_args()

    if not ruby_handler_available:
        print(f"{Fore.YELLOW}Warning: 'rmarshal' library not found. Support for {', '.join(RUBY_FORMATS)} files is disabled.{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}To enable, try running: pip install rmarshal{Style.RESET_ALL}")


    in_root = Path(args.input).resolve()
    # The base for calculating relative paths should be the parent of the input path,
    # so that the input path's name is included in the output structure.
    relative_base = in_root.parent

    out_root = Path(args.output).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    glossary = None
    if args.glossary:
        glossary_path = Path(args.glossary)
        if glossary_path.exists():
            with open(glossary_path, 'rb') as f:
                if glossary_path.suffix.lower() in ['.yaml', '.yml']:
                    glossary = yaml.safe_load(f)
                else:
                    glossary = orjson.loads(f.read())
        else:
            print(f"{Fore.YELLOW}Glossary file not found at {args.glossary}{Style.RESET_ALL}")

    include_re = re.compile(args.include_keys) if args.include_keys else None
    exclude_re = re.compile(args.exclude_keys) if args.exclude_keys else None
    csv_cols = [int(i.strip()) for i in args.csv_cols.split(",")] if args.csv_cols else None

    use_cache = not args.no_cache
    cache = TranslationCache(out_root / "translation_cache.sqlite3") if use_cache else None

    translator = GeminiTranslator(glossary=glossary)

    files_to_process = []
    for path in iter_files(in_root):
        fmt = args.format if args.format != "auto" else infer_format(path)
        if fmt:
            files_to_process.append((path, fmt))

    if not files_to_process:
        print(f"{Fore.YELLOW}No files found under {in_root}{Style.RESET_ALL}")
        return 0

    print(f"{Fore.CYAN}Discovered {len(files_to_process)} files. Starting...{Style.RESET_ALL}")
    
    tasks = []
    for path, fmt in files_to_process:
        tasks.append(asyncio.create_task(process_file(path, relative_base, out_root, translator, cache, args.lang, fmt, args.mode, include_re, exclude_re, csv_cols, args.dry_run)))

    for f in tqdm(asyncio.as_completed(tasks), total=len(tasks)):
        try:
            await f
        except RateLimitExhausted as e:
            print(f"{Fore.RED}Rate limit/quota exhausted across all configured Gemini API keys: {e}{Style.RESET_ALL}")
            # Cancel remaining tasks and stop processing
            for t in tasks:
                if t is not f and not t.done():
                    t.cancel()
            # Drain cancellations
            await asyncio.gather(*tasks, return_exceptions=True)
            if cache:
                cache.close()
            print(f"{Fore.YELLOW}Stopped due to exhausted quota. Try later or add more API keys via GEMINI_API_KEYS.{Style.RESET_ALL}")
            return 2
        except Exception as e:
            # This is a simplistic way to catch errors from tasks.
            # In a real app, you might want to associate errors with specific files.
            print(f"{Fore.RED}A task failed on {f}: {e}{Style.RESET_ALL}")

    if cache:
        cache.close()
    print(f"{Fore.GREEN}Done. Output at: {out_root}{Style.RESET_ALL}")
    return 0

if __name__ == "__main__":
    # Wrap in a try block to catch top-level exceptions
    try:
        # It's good practice to use asyncio.run() directly
        # and handle exit codes based on its result.
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Operation cancelled by user.{Style.RESET_ALL}")
        sys.exit(1)
    except Exception as e:
        print(f"{Fore.RED}An unexpected error occurred: {e}{Style.RESET_ALL}", file=sys.stderr)
        sys.exit(1)