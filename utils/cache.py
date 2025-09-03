import sqlite3
import hashlib
from pathlib import Path
from typing import Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
    hash TEXT PRIMARY KEY,
    lang TEXT NOT NULL,
    output TEXT NOT NULL
);
"""

class TranslationCache:
    def __init__(self, db_path: Path):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute(SCHEMA)
        self.conn.commit()
    
    def _key(self, text: str, lang: str) -> str:
        h = hashlib.sha256()
        h.update(lang.encode("utf-8"))
        h.update(b"\0")
        h.update(text.encode("utf-8"))
        return h.hexdigest()
    
    def get(self, text: str, lang: str) -> Optional[str]:
        k = self._key(text, lang)
        cur = self.conn.execute("SELECT output FROM cache WHERE hash = ?", (k,))
        row = cur.fetchone()
        return row[0] if row else None
    
    def put(self, text: str, lang: str, output: str) -> None:
        k = self._key(text, lang)
        self.conn.execute("INSERT OR REPLACE INTO cache(hash, lang, output) VALUES(?,?,?)", (k, lang, output))
        self.conn.commit()
    
    def close(self):
        self.conn.close()
