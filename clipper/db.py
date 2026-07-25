"""SQLite storage backend for Clipper with full-text search support."""

import sqlite3
from pathlib import Path
from typing import Optional
from datetime import datetime


DB_DIR = Path.home() / ".clipper"
DB_PATH = DB_DIR / "data.db"


def get_connection() -> sqlite3.Connection:
    """Get a database connection with WAL mode and foreign keys enabled."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def init_db() -> None:
    """Initialize the database schema and FTS5 virtual tables."""
    conn = get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS bookmarks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS snippets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT '',
                code TEXT NOT NULL DEFAULT '',
                language TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS quicknotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
        """)

        # FTS5 tables for full-text search
        conn.executescript("""
            CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
                title, content, tags,
                content='notes',
                content_rowid='id',
                tokenize='porter unicode61'
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS bookmarks_fts USING fts5(
                title, url, description, tags,
                content='bookmarks',
                content_rowid='id',
                tokenize='porter unicode61'
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS snippets_fts USING fts5(
                title, code, language, tags,
                content='snippets',
                content_rowid='id',
                tokenize='porter unicode61'
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS quicknotes_fts USING fts5(
                content, tags,
                content='quicknotes',
                content_rowid='id',
                tokenize='porter unicode61'
            );
        """)

        # Triggers to keep FTS in sync
        for table in ("notes", "bookmarks", "snippets", "quicknotes"):
            fts = f"{table}_fts"
            if table == "quicknotes":
                cols = "content, tags"
            elif table == "notes":
                cols = "title, content, tags"
            elif table == "bookmarks":
                cols = "title, url, description, tags"
            elif table == "snippets":
                cols = "title, code, language, tags"

            conn.executescript(f"""
                CREATE TRIGGER IF NOT EXISTS {table}_ai AFTER INSERT ON {table} BEGIN
                    INSERT INTO {fts}(rowid, {cols})
                    VALUES (new.id, {', '.join(f'new.{c}' for c in cols.split(', '))});
                END;

                CREATE TRIGGER IF NOT EXISTS {table}_ad AFTER DELETE ON {table} BEGIN
                    INSERT INTO {fts}({fts}, rowid, {cols})
                    VALUES ('delete', old.id, {', '.join(f'old.{c}' for c in cols.split(', '))});
                END;

                CREATE TRIGGER IF NOT EXISTS {table}_au AFTER UPDATE ON {table} BEGIN
                    INSERT INTO {fts}({fts}, rowid, {cols})
                    VALUES ('delete', old.id, {', '.join(f'old.{c}' for c in cols.split(', '))});
                    INSERT INTO {fts}(rowid, {cols})
                    VALUES (new.id, {', '.join(f'new.{c}' for c in cols.split(', '))});
                END;
            """)

        conn.commit()
    finally:
        conn.close()


def rebuild_fts_index() -> None:
    """Rebuild all FTS indexes from the source tables."""
    conn = get_connection()
    try:
        for table in ("notes", "bookmarks", "snippets", "quicknotes"):
            fts = f"{table}_fts"
            conn.execute(f"INSERT INTO {fts}({fts}) VALUES('rebuild')")
        conn.commit()
    finally:
        conn.close()
