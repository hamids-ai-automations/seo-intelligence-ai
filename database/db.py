"""SQLite persistence layer.

Deliberately thin: one connection per call, WAL mode, rows returned as dicts.
Every write path is parameterised (no string-built SQL) and every read path has a
limit, so a runaway demo cannot bloat the database or the UI.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from modules.config import DB_PATH

SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS audits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    final_url TEXT NOT NULL DEFAULT '',
    target_keyword TEXT NOT NULL DEFAULT '',
    score INTEGER NOT NULL,
    grade TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'live',
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audits_created ON audits(created_at DESC);

CREATE TABLE IF NOT EXISTS keyword_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    seed TEXT NOT NULL,
    market TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT '',
    niche TEXT NOT NULL DEFAULT '',
    ideas INTEGER NOT NULL DEFAULT 0,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS content_briefs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    primary_keyword TEXT NOT NULL,
    intent TEXT NOT NULL DEFAULT '',
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS competitor_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL,
    score REAL NOT NULL,
    source TEXT NOT NULL DEFAULT 'modelled',
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS backlink_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL,
    referring_domains INTEGER NOT NULL,
    authority_score REAL NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def db_path() -> Path:
    return Path(DB_PATH)


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db() -> None:
    """Create tables if they do not exist. Safe to call on every page load."""
    with _connect() as connection:
        connection.executescript(_SCHEMA)
        connection.execute(
            "INSERT OR IGNORE INTO settings(key, value, updated_at) VALUES(?, ?, ?)",
            ("schema_version", str(SCHEMA_VERSION), utc_now_iso()),
        )


def _insert(table: str, values: dict[str, Any]) -> int:
    columns = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    sql = (
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"  # table name is internal, values are bound
    )
    with _connect() as connection:
        cursor = connection.execute(sql, tuple(values.values()))
        return int(cursor.lastrowid or 0)


def _select(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with _connect() as connection:
        rows = connection.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def _count(table: str) -> int:
    rows = _select(f"SELECT COUNT(*) AS n FROM {table}")
    return int(rows[0]["n"]) if rows else 0


# ---------------------------------------------------------------------------
# Audits
# ---------------------------------------------------------------------------


def save_audit(
    payload: dict[str, Any],
    *,
    url: str,
    final_url: str,
    target_keyword: str,
    score: int,
    grade: str,
    source: str,
) -> int:
    return _insert(
        "audits",
        {
            "url": url,
            "final_url": final_url,
            "target_keyword": target_keyword,
            "score": int(score),
            "grade": grade,
            "source": source,
            "payload": json.dumps(payload, ensure_ascii=False),
            "created_at": utc_now_iso(),
        },
    )


def list_audits(limit: int = 50) -> list[dict[str, Any]]:
    rows = _select(
        "SELECT id, url, final_url, target_keyword, score, grade, source, created_at "
        "FROM audits ORDER BY id DESC LIMIT ?",
        (int(limit),),
    )
    return rows


def get_audit(audit_id: int) -> dict[str, Any] | None:
    rows = _select("SELECT * FROM audits WHERE id = ?", (int(audit_id),))
    if not rows:
        return None
    row = rows[0]
    row["payload_data"] = json.loads(row["payload"])
    return row


def delete_audit(audit_id: int) -> bool:
    with _connect() as connection:
        cursor = connection.execute("DELETE FROM audits WHERE id = ?", (int(audit_id),))
        return cursor.rowcount > 0


def score_history(limit: int = 20) -> list[dict[str, Any]]:
    """Oldest-to-newest score series for the history chart."""
    rows = _select(
        "SELECT id, score, created_at, url FROM audits ORDER BY id DESC LIMIT ?",
        (int(limit),),
    )
    return list(reversed(rows))


def audit_stats() -> dict[str, Any]:
    rows = _select("SELECT COUNT(*) AS total, AVG(score) AS avg_score, MAX(score) AS best FROM audits")
    row = rows[0] if rows else {"total": 0, "avg_score": 0, "best": 0}
    return {
        "total": int(row["total"] or 0),
        "avg_score": round(float(row["avg_score"] or 0), 1),
        "best": int(row["best"] or 0),
    }


# ---------------------------------------------------------------------------
# Keyword plans, briefs, competitors, backlinks
# ---------------------------------------------------------------------------


def save_keyword_plan(
    payload: dict[str, Any], *, seed: str, market: str, language: str, niche: str, ideas: int
) -> int:
    return _insert(
        "keyword_plans",
        {
            "seed": seed,
            "market": market,
            "language": language,
            "niche": niche,
            "ideas": int(ideas),
            "payload": json.dumps(payload, ensure_ascii=False),
            "created_at": utc_now_iso(),
        },
    )


def list_keyword_plans(limit: int = 25) -> list[dict[str, Any]]:
    return _select(
        "SELECT id, seed, market, language, niche, ideas, created_at FROM keyword_plans ORDER BY id DESC LIMIT ?",
        (int(limit),),
    )


def save_content_brief(payload: dict[str, Any], *, primary_keyword: str, intent: str) -> int:
    return _insert(
        "content_briefs",
        {
            "primary_keyword": primary_keyword,
            "intent": intent,
            "payload": json.dumps(payload, ensure_ascii=False),
            "created_at": utc_now_iso(),
        },
    )


def list_content_briefs(limit: int = 25) -> list[dict[str, Any]]:
    return _select(
        "SELECT id, primary_keyword, intent, created_at FROM content_briefs ORDER BY id DESC LIMIT ?",
        (int(limit),),
    )


def save_competitor_snapshot(payload: dict[str, Any], *, domain: str, score: float, source: str) -> int:
    return _insert(
        "competitor_snapshots",
        {
            "domain": domain,
            "score": float(score),
            "source": source,
            "payload": json.dumps(payload, ensure_ascii=False),
            "created_at": utc_now_iso(),
        },
    )


def list_competitor_snapshots(limit: int = 50) -> list[dict[str, Any]]:
    return _select(
        "SELECT id, domain, score, source, created_at FROM competitor_snapshots ORDER BY id DESC LIMIT ?",
        (int(limit),),
    )


def save_backlink_profile(
    payload: dict[str, Any], *, domain: str, referring_domains: int, authority_score: float
) -> int:
    return _insert(
        "backlink_profiles",
        {
            "domain": domain,
            "referring_domains": int(referring_domains),
            "authority_score": float(authority_score),
            "payload": json.dumps(payload, ensure_ascii=False),
            "created_at": utc_now_iso(),
        },
    )


def list_backlink_profiles(limit: int = 25) -> list[dict[str, Any]]:
    return _select(
        "SELECT id, domain, referring_domains, authority_score, created_at FROM backlink_profiles ORDER BY id DESC LIMIT ?",
        (int(limit),),
    )


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------


def set_setting(key: str, value: str) -> None:
    with _connect() as connection:
        connection.execute(
            "INSERT INTO settings(key, value, updated_at) VALUES(?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
            (key, value, utc_now_iso()),
        )


def get_setting(key: str, default: str = "") -> str:
    rows = _select("SELECT value FROM settings WHERE key = ?", (key,))
    return str(rows[0]["value"]) if rows else default


def all_settings() -> dict[str, str]:
    return {str(row["key"]): str(row["value"]) for row in _select("SELECT key, value FROM settings")}


def table_counts() -> dict[str, int]:
    return {
        "audits": _count("audits"),
        "keyword_plans": _count("keyword_plans"),
        "content_briefs": _count("content_briefs"),
        "competitor_snapshots": _count("competitor_snapshots"),
        "backlink_profiles": _count("backlink_profiles"),
    }


def reset_demo_data() -> None:
    """Delete rows from the demo tables (settings are preserved)."""
    with _connect() as connection:
        for table in (
            "audits",
            "keyword_plans",
            "content_briefs",
            "competitor_snapshots",
            "backlink_profiles",
        ):
            connection.execute(f"DELETE FROM {table}")  # table names are module constants


def database_size_kb() -> float:
    path = db_path()
    if not path.exists():
        return 0.0
    return round(path.stat().st_size / 1024, 1)
