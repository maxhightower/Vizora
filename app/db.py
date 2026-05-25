import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

from .config import DB_PATH


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                kind        TEXT NOT NULL,        -- 'capture' | 'generated'
                title       TEXT,
                source_url  TEXT,
                image_file  TEXT NOT NULL,        -- filename under data/images
                prompt      TEXT,                 -- for generated items
                metadata    TEXT,                 -- JSON blob (e.g. extracted image urls)
                created_at  TEXT NOT NULL
            )
            """
        )


def _row_to_item(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    item["metadata"] = json.loads(item["metadata"]) if item["metadata"] else None
    item["image_url"] = f"/images/{item['image_file']}"
    return item


def add_item(
    *,
    kind: str,
    image_file: str,
    title: Optional[str] = None,
    source_url: Optional[str] = None,
    prompt: Optional[str] = None,
    metadata: Optional[dict] = None,
) -> dict[str, Any]:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO items (kind, title, source_url, image_file, prompt, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                kind,
                title,
                source_url,
                image_file,
                prompt,
                json.dumps(metadata) if metadata is not None else None,
                created_at,
            ),
        )
        new_id = cur.lastrowid
    return get_item(new_id)


def list_items() -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM items ORDER BY id DESC").fetchall()
    return [_row_to_item(r) for r in rows]


def get_item(item_id: int) -> Optional[dict[str, Any]]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return _row_to_item(row) if row else None


def delete_item(item_id: int) -> Optional[str]:
    """Delete an item, returning its image filename so the caller can remove the file."""
    with _connect() as conn:
        row = conn.execute("SELECT image_file FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            return None
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    return row["image_file"]
