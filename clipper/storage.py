"""Data management layer for Clipper."""

import json
from datetime import datetime
from typing import Any, Optional

from clipper.db import get_connection, init_db


class Storage:
    """High-level data access for notes, bookmarks, snippets, and quicknotes."""

    def __init__(self) -> None:
        init_db()

    # ── Notes ──────────────────────────────────────────────────────────

    def add_note(
        self, title: str, content: str, tags: str = "", pinned: bool = False
    ) -> dict[str, Any]:
        conn = get_connection()
        try:
            cur = conn.execute(
                "INSERT INTO notes (title, content, tags, pinned) VALUES (?, ?, ?, ?)",
                (title, content, tags, int(pinned)),
            )
            conn.commit()
            return self.get_note(cur.lastrowid, conn=conn)
        finally:
            conn.close()

    def get_note(self, note_id: int, *, conn: Any = None) -> Optional[dict[str, Any]]:
        should_close = conn is None
        if conn is None:
            conn = get_connection()
        try:
            row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def update_note(
        self,
        note_id: int,
        *,
        title: str | None = None,
        content: str | None = None,
        tags: str | None = None,
        pinned: bool | None = None,
    ) -> Optional[dict[str, Any]]:
        conn = get_connection()
        try:
            existing = self.get_note(note_id, conn=conn)
            if not existing:
                return None
            updates: dict[str, Any] = {}
            if title is not None:
                updates["title"] = title
            if content is not None:
                updates["content"] = content
            if tags is not None:
                updates["tags"] = tags
            if pinned is not None:
                updates["pinned"] = int(pinned)
            if not updates:
                return existing
            updates["updated_at"] = datetime.utcnow().isoformat()
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE notes SET {set_clause} WHERE id = ?",
                (*updates.values(), note_id),
            )
            conn.commit()
            return self.get_note(note_id, conn=conn)
        finally:
            conn.close()

    def delete_note(self, note_id: int) -> bool:
        conn = get_connection()
        try:
            cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def list_notes(self, pinned_only: bool = False) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            query = "SELECT * FROM notes"
            if pinned_only:
                query += " WHERE pinned = 1"
            query += " ORDER BY pinned DESC, updated_at DESC"
            return [dict(r) for r in conn.execute(query).fetchall()]
        finally:
            conn.close()

    def pin_note(self, note_id: int) -> bool:
        result = self.update_note(note_id, pinned=True)
        return result is not None

    def unpin_note(self, note_id: int) -> bool:
        result = self.update_note(note_id, pinned=False)
        return result is not None

    def search_notes(self, query: str) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT n.* FROM notes n
                JOIN notes_fts fts ON n.id = fts.rowid
                WHERE notes_fts MATCH ?
                ORDER BY rank
                """,
                (query,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ── Bookmarks ──────────────────────────────────────────────────────

    def add_bookmark(
        self, title: str, url: str, description: str = "", tags: str = ""
    ) -> dict[str, Any]:
        conn = get_connection()
        try:
            cur = conn.execute(
                "INSERT INTO bookmarks (title, url, description, tags) VALUES (?, ?, ?, ?)",
                (title, url, description, tags),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM bookmarks WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return dict(row)
        finally:
            conn.close()

    def delete_bookmark(self, bookmark_id: int) -> bool:
        conn = get_connection()
        try:
            cur = conn.execute("DELETE FROM bookmarks WHERE id = ?", (bookmark_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def list_bookmarks(self) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            return [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM bookmarks ORDER BY created_at DESC"
                ).fetchall()
            ]
        finally:
            conn.close()

    def search_bookmarks(self, query: str) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT b.* FROM bookmarks b
                JOIN bookmarks_fts fts ON b.id = fts.rowid
                WHERE bookmarks_fts MATCH ?
                ORDER BY rank
                """,
                (query,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ── Snippets ───────────────────────────────────────────────────────

    def add_snippet(
        self,
        title: str,
        code: str,
        language: str = "",
        tags: str = "",
    ) -> dict[str, Any]:
        conn = get_connection()
        try:
            cur = conn.execute(
                "INSERT INTO snippets (title, code, language, tags) VALUES (?, ?, ?, ?)",
                (title, code, language, tags),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM snippets WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return dict(row)
        finally:
            conn.close()

    def delete_snippet(self, snippet_id: int) -> bool:
        conn = get_connection()
        try:
            cur = conn.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def list_snippets(self, language: str | None = None) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            query = "SELECT * FROM snippets"
            params: list[str] = []
            if language:
                query += " WHERE LOWER(language) = LOWER(?)"
                params.append(language)
            query += " ORDER BY created_at DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]
        finally:
            conn.close()

    def search_snippets(self, query: str) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT s.* FROM snippets s
                JOIN snippets_fts fts ON s.id = fts.rowid
                WHERE snippets_fts MATCH ?
                ORDER BY rank
                """,
                (query,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ── Quick Notes ────────────────────────────────────────────────────

    def add_quicknote(self, content: str, tags: str = "") -> dict[str, Any]:
        conn = get_connection()
        try:
            cur = conn.execute(
                "INSERT INTO quicknotes (content, tags) VALUES (?, ?)",
                (content, tags),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM quicknotes WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return dict(row)
        finally:
            conn.close()

    def delete_quicknote(self, qn_id: int) -> bool:
        conn = get_connection()
        try:
            cur = conn.execute("DELETE FROM quicknotes WHERE id = ?", (qn_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def list_quicknotes(self) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            return [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM quicknotes ORDER BY created_at DESC"
                ).fetchall()
            ]
        finally:
            conn.close()

    def search_quicknotes(self, query: str) -> list[dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT q.* FROM quicknotes q
                JOIN quicknotes_fts fts ON q.id = fts.rowid
                WHERE quicknotes_fts MATCH ?
                ORDER BY rank
                """,
                (query,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ── Universal Search ───────────────────────────────────────────────

    def universal_search(self, query: str) -> dict[str, list[dict[str, Any]]]:
        return {
            "notes": self.search_notes(query),
            "bookmarks": self.search_bookmarks(query),
            "snippets": self.search_snippets(query),
            "quicknotes": self.search_quicknotes(query),
        }

    # ── Stats ──────────────────────────────────────────────────────────

    def get_stats(self) -> dict[str, Any]:
        conn = get_connection()
        try:
            note_count = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
            bookmark_count = conn.execute("SELECT COUNT(*) FROM bookmarks").fetchone()[0]
            snippet_count = conn.execute("SELECT COUNT(*) FROM snippets").fetchone()[0]
            qn_count = conn.execute("SELECT COUNT(*) FROM quicknotes").fetchone()[0]
            pinned_count = conn.execute(
                "SELECT COUNT(*) FROM notes WHERE pinned = 1"
            ).fetchone()[0]

            languages = [
                dict(r)
                for r in conn.execute(
                    "SELECT language, COUNT(*) as cnt FROM snippets WHERE language != '' GROUP BY language ORDER BY cnt DESC LIMIT 10"
                ).fetchall()
            ]

            recent_notes = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, title, updated_at FROM notes ORDER BY updated_at DESC LIMIT 5"
                ).fetchall()
            ]
            recent_bookmarks = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, title, created_at FROM bookmarks ORDER BY created_at DESC LIMIT 5"
                ).fetchall()
            ]
            recent_snippets = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, title, language, created_at FROM snippets ORDER BY created_at DESC LIMIT 5"
                ).fetchall()
            ]

            return {
                "total_notes": note_count,
                "total_bookmarks": bookmark_count,
                "total_snippets": snippet_count,
                "total_quicknotes": qn_count,
                "total_all": note_count + bookmark_count + snippet_count + qn_count,
                "pinned_notes": pinned_count,
                "languages": languages,
                "recent_notes": recent_notes,
                "recent_bookmarks": recent_bookmarks,
                "recent_snippets": recent_snippets,
            }
        finally:
            conn.close()

    # ── Import / Export ────────────────────────────────────────────────

    def export_all(self) -> dict[str, Any]:
        conn = get_connection()
        try:
            return {
                "exported_at": datetime.utcnow().isoformat(),
                "version": "1.0.0",
                "notes": [dict(r) for r in conn.execute("SELECT * FROM notes").fetchall()],
                "bookmarks": [
                    dict(r) for r in conn.execute("SELECT * FROM bookmarks").fetchall()
                ],
                "snippets": [
                    dict(r) for r in conn.execute("SELECT * FROM snippets").fetchall()
                ],
                "quicknotes": [
                    dict(r)
                    for r in conn.execute("SELECT * FROM quicknotes").fetchall()
                ],
            }
        finally:
            conn.close()

    def import_data(self, data: dict[str, Any]) -> dict[str, int]:
        conn = get_connection()
        counts: dict[str, int] = {}
        try:
            for table in ("notes", "bookmarks", "snippets", "quicknotes"):
                items = data.get(table, [])
                if items:
                    cols_map = {
                        "notes": ("title", "content", "tags", "pinned"),
                        "bookmarks": ("title", "url", "description", "tags"),
                        "snippets": ("title", "code", "language", "tags"),
                        "quicknotes": ("content", "tags"),
                    }
                    cols = cols_map[table]
                    placeholders = ", ".join("?" for _ in cols)
                    col_names = ", ".join(cols)
                    conn.executemany(
                        f"INSERT INTO {table} ({col_names}) VALUES ({placeholders})",
                        [tuple(item.get(c, "") for c in cols) for item in items],
                    )
                    counts[table] = len(items)
            conn.commit()
            return counts
        finally:
            conn.close()

    def clear_all(self) -> None:
        conn = get_connection()
        try:
            for table in ("notes", "bookmarks", "snippets", "quicknotes"):
                conn.execute(f"DELETE FROM {table}")
            conn.commit()
        finally:
            conn.close()
