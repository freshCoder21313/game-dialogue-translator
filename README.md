# Game Dialogue Translator (Gemini-powered, Python)

A CLI tool that scans game folders, detects dialogue files, and translates them using the Google Gemini API while preserving the original file structure and formats.

> ⚠️ This is a starter template. You can extend handlers or plug in more formats as needed.

## Features
- Scans an input folder recursively.
- Supports multiple file formats: **JSON, XML, CSV, TXT, YAML/YML**.
- Heuristics and optional filters to translate only specific dialogue keys.
- Caching layer to avoid re-translating identical text, saving API costs.
- Preserves the original directory structure in the output folder.
- Dry-run mode for safe previews.
- Glossary support to maintain consistent translations for specific terms.

## Requirements
- Python 3.11+
- One or more Google Gemini API keys.

### Installation
1.  **Clone the repository and navigate into it.**
2.  **Create and activate a virtual environment:**
    ```bash
    python -m venv .venv
    # On Windows
    .venv\Scripts\activate
    # On macOS/Linux
    source .venv/bin/activate
    ```
3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
4.  **Configure your API key(s):**
    -   Copy the example `.env.example` file to a new file named `.env`.
    -   Open the `.env` file and configure Gemini API keys:
    ```bash
    # Single key (backward compatible)
    GEMINI_API_KEY="YOUR_API_KEY_HERE"

    # Or multiple keys (comma/semicolon/newline-separated)
    GEMINI_API_KEYS="key1,key2;key3\nkey4"
    ```
    The app rotates keys on 429/quota errors. If all keys are exhausted, translation stops.

### Quota exhaustion behavior
- The app rotates through keys from `GEMINI_API_KEYS` (and `GEMINI_API_KEY` if present).
- If all keys hit 429/quota errors, it cancels pending tasks and stops, advising you to add more keys or try later.

### Quick Start
To translate all supported files in the `demo` folder into Vietnamese:
```bash
python main.py --input ./demo --lang vi
```
The translated files will appear in `./translated_output/demo/`.

### Command-Line Arguments
-   `--input <path>`: (Required) Path to the input folder.
-   `--output <path>`: Path to the output folder. (Default: `./translated_output`)
-   `--lang <lang_code>`: (Required) Target language code (e.g., `vi`, `en`, `ja`).
-   `--format <format>`: Force a specific format. (Default: `auto`). Choices: `auto`, `json`, `xml`, `csv`, `txt`, `yaml`, `yml`.
-   `--mode <mode>`: `all` to translate all strings, or `dialog` to use heuristics for dialogue-like keys. (Default: `all`).
-   `--include-keys <regex>`: Regex for keys to include (for JSON/XML).
-   `--exclude-keys <regex>`: Regex for keys to exclude (for JSON/XML).
-   `--csv-cols <indices>`: Comma-separated column indices to translate in CSV files (e.g., `"0,2"`).
-   `--glossary <path>`: Path to a JSON or YAML glossary file for consistent term translation.
-   `--dry-run`: Preview the translation plan without writing any files.
-   `--no-cache`: Disable the translation cache.

### A Note on Ruby Marshal formats (`.rvdata2`, `.rxdata`)
Support for these formats depends on a Ruby Marshal backend. You can install ONE of the following:
```bash
# Option 1: C extension (faster when available)
pip install rmarshal

# Option 2: Pure Python
pip install ruby-marshal
```
The tool will auto-detect whichever backend is available. If none is installed, these formats are disabled and skipped gracefully.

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
│  ├─ txt_handler.py
│  ├─ yaml_handler.py
│  └─ ruby_marshal_handler.py
├─ utils/
│  ├─ fs.py
│  ├─ cache.py
│  └─ detect_encoding.py
└─ demo/
   └─ sample_dialog.json
```

## License
MIT