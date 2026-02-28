"""Database module with aiosqlite - tables initialization and CRUD operations."""

from __future__ import annotations

import aiosqlite
from datetime import datetime
from pathlib import Path

# Path to SQLite database file
DB_PATH = Path(__file__).parent / "data" / "bot.db"

# SQL for table creation
CREATE_TABLES_SQL = """
-- Settings: single row for global bot configuration
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    current_tone TEXT NOT NULL DEFAULT 'Экспертный',
    is_auto_publish INTEGER NOT NULL DEFAULT 0,
    parse_interval_minutes INTEGER NOT NULL DEFAULT 60
);

-- Insert default settings if table is empty
INSERT OR IGNORE INTO settings (id, current_tone, is_auto_publish, parse_interval_minutes)
VALUES (1, 'Экспертный', 0, 60);

-- Sources: URLs for parsing
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE
);

-- History: parsed articles to avoid duplicates
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    parsed_at TEXT NOT NULL,
    UNIQUE(url)
);

-- Index for faster history lookups
CREATE INDEX IF NOT EXISTS idx_history_url ON history(url);
"""


async def init_db() -> None:
    """Initialize database and create tables if they don't exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.executescript(CREATE_TABLES_SQL)
        await db.commit()


# --- Settings CRUD ---

async def get_settings() -> dict:
    """Get current settings. Returns dict with keys: current_tone, is_auto_publish, parse_interval_minutes."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT current_tone, is_auto_publish, parse_interval_minutes FROM settings WHERE id = 1"
        ) as cursor:
            row = await cursor.fetchone()
    if row is None:
        raise RuntimeError("Settings row not found")
    return {
        "current_tone": row["current_tone"],
        "is_auto_publish": bool(row["is_auto_publish"]),
        "parse_interval_minutes": row["parse_interval_minutes"],
    }


async def update_settings(
    *,
    current_tone: str | None = None,
    is_auto_publish: bool | None = None,
    parse_interval_minutes: int | None = None,
) -> None:
    """Update settings. Only provided fields are updated."""
    updates: list[str] = []
    params: list[object] = []
    if current_tone is not None:
        updates.append("current_tone = ?")
        params.append(current_tone)
    if is_auto_publish is not None:
        updates.append("is_auto_publish = ?")
        params.append(1 if is_auto_publish else 0)
    if parse_interval_minutes is not None:
        updates.append("parse_interval_minutes = ?")
        params.append(parse_interval_minutes)
    if not updates:
        return
    params.append(1)
    sql = f"UPDATE settings SET {', '.join(updates)} WHERE id = ?"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(sql, params)
        await db.commit()


# --- Sources CRUD ---

async def add_source(url: str) -> int:
    """Add source URL. Returns new row id. Raises on duplicate."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO sources (url) VALUES (?)",
            (url,),
        )
        await db.commit()
        return cursor.lastrowid or 0


async def get_all_sources() -> list[dict]:
    """Get all source URLs. Returns list of dicts with id, url."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT id, url FROM sources ORDER BY id") as cursor:
            rows = await cursor.fetchall()
    return [{"id": r["id"], "url": r["url"]} for r in rows]


async def delete_source(source_id: int) -> bool:
    """Delete source by id. Returns True if deleted."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM sources WHERE id = ?", (source_id,))
        await db.commit()
        return cursor.rowcount > 0


async def source_exists(url: str) -> bool:
    """Check if URL already exists in sources."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM sources WHERE url = ? LIMIT 1",
            (url,),
        ) as cursor:
            row = await cursor.fetchone()
    return row is not None


# --- History CRUD ---

async def add_to_history(url: str) -> int:
    """Add URL to history with current timestamp. Returns new row id or updates existing."""
    parsed_at = datetime.utcnow().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO history (url, parsed_at) VALUES (?, ?)
            ON CONFLICT(url) DO UPDATE SET parsed_at = excluded.parsed_at
            """,
            (url, parsed_at),
        )
        await db.commit()
        cursor = await db.execute("SELECT id FROM history WHERE url = ?", (url,))
        row = await cursor.fetchone()
    return row[0] if row else 0


async def is_in_history(url: str) -> bool:
    """Check if URL was already parsed."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM history WHERE url = ? LIMIT 1",
            (url,),
        ) as cursor:
            row = await cursor.fetchone()
    return row is not None


async def get_history_count() -> int:
    """Return number of entries in history."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM history") as cursor:
            row = await cursor.fetchone()
    return row[0] if row else 0


async def clear_history() -> int:
    """Clear all history. Returns number of deleted rows."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM history")
        await db.commit()
        return cursor.rowcount or 0
