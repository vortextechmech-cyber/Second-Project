import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .database import connect
from .models import BookmarkCreate, ItemCreate, NoteCreate


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def serialize(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    item["tags"] = json.loads(item["tags"])
    return item


class ItemRepository:
    def __init__(self, path: Path):
        self.path = path

    def create(self, item: ItemCreate) -> dict[str, Any]:
        now = timestamp()
        values: dict[str, Any] = {
            "type": item.type,
            "title": item.title,
            "body": item.body if isinstance(item, NoteCreate) else None,
            "url": str(item.url) if isinstance(item, BookmarkCreate) else None,
            "description": (
                item.description if isinstance(item, BookmarkCreate) else None
            ),
            "tags": json.dumps(item.tags, ensure_ascii=False),
            "created_at": now,
            "updated_at": now,
        }
        with connect(self.path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO items
                    (type, title, body, url, description, tags, created_at, updated_at)
                VALUES
                    (:type, :title, :body, :url, :description, :tags, :created_at, :updated_at)
                """,
                values,
            )
            row = connection.execute(
                "SELECT * FROM items WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        return serialize(row)

    def get(self, item_id: int) -> dict[str, Any] | None:
        with connect(self.path) as connection:
            row = connection.execute(
                "SELECT * FROM items WHERE id = ?", (item_id,)
            ).fetchone()
        return serialize(row) if row else None

    def list(
        self, query: str | None = None, item_type: str | None = None, tag: str | None = None
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if query:
            clauses.append(
                "(title LIKE ? ESCAPE '\\' OR body LIKE ? ESCAPE '\\' "
                "OR description LIKE ? ESCAPE '\\' OR url LIKE ? ESCAPE '\\')"
            )
            escaped_query = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped_query}%"
            params.extend([pattern] * 4)
        if item_type:
            clauses.append("type = ?")
            params.append(item_type)
        if tag:
            clauses.append(
                "EXISTS (SELECT 1 FROM json_each(items.tags) WHERE lower(value) = lower(?))"
            )
            params.append(tag)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with connect(self.path) as connection:
            rows = connection.execute(
                f"SELECT * FROM items{where} ORDER BY updated_at DESC, id DESC", params
            ).fetchall()
        return [serialize(row) for row in rows]

    def update(self, item_id: int, values: dict[str, Any]) -> dict[str, Any] | None:
        current = self.get(item_id)
        if current is None:
            return None

        updated = {**current, **values}
        now = timestamp()
        with connect(self.path) as connection:
            connection.execute(
                """
                UPDATE items
                SET title = ?, body = ?, url = ?, description = ?, tags = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    updated["title"],
                    updated["body"],
                    updated["url"],
                    updated["description"],
                    json.dumps(updated["tags"], ensure_ascii=False),
                    now,
                    item_id,
                ),
            )
            row = connection.execute(
                "SELECT * FROM items WHERE id = ?", (item_id,)
            ).fetchone()
        return serialize(row)

    def delete(self, item_id: int) -> bool:
        with connect(self.path) as connection:
            cursor = connection.execute("DELETE FROM items WHERE id = ?", (item_id,))
        return cursor.rowcount > 0
