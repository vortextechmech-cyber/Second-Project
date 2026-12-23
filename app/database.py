import os
import sqlite3
from pathlib import Path


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent.parent / "notes.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK (type IN ('note', 'bookmark')),
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    body TEXT,
    url TEXT,
    description TEXT,
    tags TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(tags)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (
        (type = 'note' AND url IS NULL AND description IS NULL)
        OR
        (type = 'bookmark' AND body IS NULL AND url IS NOT NULL AND description IS NOT NULL)
    )
);
CREATE INDEX IF NOT EXISTS idx_items_type ON items(type);
CREATE INDEX IF NOT EXISTS idx_items_updated_at ON items(updated_at DESC);
"""


def database_path() -> Path:
    return Path(os.environ.get("NOTES_DATABASE_PATH", str(DEFAULT_DATABASE_PATH)))


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(path: Path) -> None:
    with connect(path) as connection:
        connection.executescript(SCHEMA)
