# Game Dialogue Translator (Gemini-powered, Python)

A skeleton CLI tool that scans game folders (e.g., RPG Maker's `www`, Ren'Py, etc.), detects dialogue text files, and translates them with Google's Gemini API while preserving file structure and formats.

> ⚠️ This is a starter template. You can extend handlers or plug in more formats (e.g., `.rvdata2`, `.rpgsave`) as needed.

## Features
- Scan input folder recursively and process text-like files (JSON, XML, CSV, TXT).
- Heuristics and optional filters to only translate likely dialogue keys.
- Caching layer to avoid duplicate API calls.
- Preserves structure and writes to a mirrored `translated_output` tree.
- Dry-run mode for safe preview.

## Requirements
- Python 3.11+
- A Google Gemini API key (env var `GEMINI_API_KEY`)
- Optional: `apktool` on PATH if you plan to unpack/repack APKs externally (not automated in this template).

### Install
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # then edit .env to add your key
```

### Quick Start
```bash
python main.py --input ./demo --lang vi --output ./translated_output
```
- `--format auto|json|xml|csv|txt` (default: auto)
- `--mode all|dialog` (default: all)  # 'dialog' uses simple heuristics + include/exclude filters
- `--include-keys "name|dialog|text"` (regex)  # only for json/xml key names
- `--exclude-keys "path|file|url"` (regex)
- `--csv-cols "2,3"`  # translate only selected csv column indices (0-based). Omit to translate all text columns
- `--dry-run`  # show planned work, no writes
- `--no-cache`  # disable translation cache

### Example
```bash
python main.py --input ./demo --lang en --output ./translated_output --include-keys "name|text|dialog" --mode dialog
```

### Notes
- APKs: use external tools to extract the APK (e.g., `apktool d app.apk -o extracted_apk`), then run this tool on the extracted assets (usually `assets/` or `res/raw/`). Repacking is outside this template's scope.
- RPG Maker MV/MZ (`www`): JSON event data in `www/data/*.json` often contains strings in `name`, `note`, `text` arrays; this template's JSON handler will traverse *all* string values unless filtered by `--mode dialog` + `--include-keys`.
- Custom formats (`.rvdata2`, `.rpgsave`, `.rxdata`, etc.) are not implemented here—add a handler in `file_handlers/` and wire it in `main.py`.

## Project Layout
```
game-dialogue-translator/
├─ main.py
├─ ai_translator.py
├─ requirements.txt
├─ .env.example
├─ file_handlers/
│  ├─ json_handler.py
│  ├─ xml_handler.py
│  ├─ csv_handler.py
│  └─ txt_handler.py
├─ utils/
│  ├─ fs.py
│  ├─ cache.py
│  └─ detect_encoding.py
└─ demo/
   └─ sample_dialog.json
```

## License
MIT (do whatever, but no warranty).
