"""
Unified Moderation Case Ledger (SQLite: data/cases.db).
Provides guild-scoped sequential Case IDs (#1, #2, #3, ...) for bans, tempbans,
softbans, kicks, unbans, timeouts, untimeouts, and warnings.
All async helpers run via `asyncio.to_thread` so disk I/O never blocks Discord's event loop.
"""

import asyncio
import os
import sqlite3
import threading
import time
from typing import Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CASES_DB_PATH = os.path.join(BASE_DIR, "data", "cases.db")
_db_lock = threading.Lock()
_initialized = False


def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(CASES_DB_PATH), exist_ok=True)
    con = sqlite3.connect(CASES_DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def _ensure_init():
    global _initialized
    if _initialized and os.path.exists(CASES_DB_PATH):
        return
    with _connect() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS guild_counters (
                guild_id TEXT PRIMARY KEY,
                next_case_id INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS cases (
                guild_id TEXT NOT NULL,
                case_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                target_id TEXT NOT NULL,
                target_name TEXT NOT NULL DEFAULT '',
                mod_id TEXT NOT NULL,
                mod_name TEXT NOT NULL DEFAULT '',
                reason TEXT NOT NULL DEFAULT 'No reason provided.',
                expires_at REAL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL,
                PRIMARY KEY (guild_id, case_id)
            )
            """
        )
        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_cases_target ON cases (guild_id, target_id, case_id DESC)"
        )
        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_cases_tempban ON cases (action, active, expires_at)"
        )
        # Safe additive schema migration for existing data/cases.db files
        cols = [r["name"] for r in con.execute("PRAGMA table_info(cases)").fetchall()]
        if "updated_by" not in cols:
            con.execute("ALTER TABLE cases ADD COLUMN updated_by TEXT NOT NULL DEFAULT ''")
        con.commit()
    _initialized = True


def add_case(
    guild_id,
    action: str,
    target_id,
    target_name: str,
    mod_id,
    mod_name: str,
    reason: str = "No reason provided.",
    expires_at: Optional[float] = None,
) -> int:
    gid = str(guild_id)
    now = time.time()
    clean_reason = (str(reason or "No reason provided.")).strip()[:500]
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            row = con.execute(
                "SELECT next_case_id FROM guild_counters WHERE guild_id = ?", (gid,)
            ).fetchone()
            if row:
                case_id = int(row["next_case_id"])
                con.execute(
                    "UPDATE guild_counters SET next_case_id = ? WHERE guild_id = ?",
                    (case_id + 1, gid),
                )
            else:
                case_id = 1
                con.execute(
                    "INSERT INTO guild_counters (guild_id, next_case_id) VALUES (?, ?)",
                    (gid, 2),
                )
            con.execute(
                """
                INSERT INTO cases
                    (guild_id, case_id, action, target_id, target_name, mod_id, mod_name, reason, expires_at, active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    gid,
                    case_id,
                    str(action).upper(),
                    str(target_id),
                    str(target_name or target_id)[:80],
                    str(mod_id),
                    str(mod_name or mod_id)[:80],
                    clean_reason,
                    float(expires_at) if expires_at else None,
                    now,
                ),
            )
            con.commit()
            return case_id


def get_case(guild_id, case_id: int) -> Optional[dict]:
    gid = str(guild_id)
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            row = con.execute(
                "SELECT * FROM cases WHERE guild_id = ? AND case_id = ?",
                (gid, int(case_id)),
            ).fetchone()
            return dict(row) if row else None


def get_user_history(guild_id, target_id, limit: int = 10, offset: int = 0) -> tuple[list[dict], dict]:
    gid = str(guild_id)
    tid = str(target_id)
    lim = max(1, min(int(limit), 25))
    off = max(0, int(offset))
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            rows = con.execute(
                "SELECT * FROM cases WHERE guild_id = ? AND target_id = ? ORDER BY case_id DESC LIMIT ? OFFSET ?",
                (gid, tid, lim, off),
            ).fetchall()
            counts_rows = con.execute(
                "SELECT action, COUNT(*) AS cnt FROM cases WHERE guild_id = ? AND target_id = ? GROUP BY action",
                (gid, tid),
            ).fetchall()
            counts = {r["action"]: int(r["cnt"]) for r in counts_rows}
            return [dict(r) for r in rows], counts


def update_reason(guild_id, case_id: int, new_reason: str, updated_by: str = "") -> Optional[dict]:
    gid = str(guild_id)
    clean_reason = (str(new_reason or "")).strip()[:500]
    clean_by = (str(updated_by or "")).strip()[:100]
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            cur = con.execute(
                "UPDATE cases SET reason = ?, updated_by = ? WHERE guild_id = ? AND case_id = ?",
                (clean_reason, clean_by, gid, int(case_id)),
            )
            con.commit()
            if (cur.rowcount or 0) == 0:
                return None
            row = con.execute(
                "SELECT * FROM cases WHERE guild_id = ? AND case_id = ?",
                (gid, int(case_id)),
            ).fetchone()
            return dict(row) if row else None


def get_expired_tempbans(now_ts: Optional[float] = None) -> list[dict]:
    now = now_ts if now_ts is not None else time.time()
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            rows = con.execute(
                "SELECT * FROM cases WHERE action = 'TEMPBAN' AND active = 1 AND expires_at IS NOT NULL AND expires_at <= ?",
                (now,),
            ).fetchall()
            return [dict(r) for r in rows]


def mark_case_inactive(guild_id, case_id: int):
    gid = str(guild_id)
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            con.execute(
                "UPDATE cases SET active = 0 WHERE guild_id = ? AND case_id = ?",
                (gid, int(case_id)),
            )
            con.commit()


def deactivate_active_tempbans(guild_id, target_id) -> int:
    """Marks any active TEMPBAN cases for (guild_id, target_id) inactive so stale timers never lift manual bans."""
    gid = str(guild_id)
    tid = str(target_id)
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            cur = con.execute(
                "UPDATE cases SET active = 0 WHERE guild_id = ? AND target_id = ? AND action = 'TEMPBAN' AND active = 1",
                (gid, tid),
            )
            con.commit()
            return int(cur.rowcount or 0)


def mark_user_warns_inactive(guild_id, target_id) -> int:
    """Marks all active WARN cases for (guild_id, target_id) inactive when warnings are cleared."""
    gid = str(guild_id)
    tid = str(target_id)
    with _db_lock:
        _ensure_init()
        with _connect() as con:
            cur = con.execute(
                "UPDATE cases SET active = 0 WHERE guild_id = ? AND target_id = ? AND action = 'WARN' AND active = 1",
                (gid, tid),
            )
            con.commit()
            return int(cur.rowcount or 0)


def delete_guild_cases(guild_id) -> int:
    gid = str(guild_id)
    with _db_lock:
        if not os.path.exists(CASES_DB_PATH):
            return 0
        _ensure_init()
        with _connect() as con:
            c1 = con.execute("DELETE FROM cases WHERE guild_id = ?", (gid,)).rowcount or 0
            c2 = con.execute("DELETE FROM guild_counters WHERE guild_id = ?", (gid,)).rowcount or 0
            con.commit()
            return int(c1) + int(c2)


# ── Non-blocking async wrappers for Discord event loop ──
async def add_case_async(*args, **kwargs) -> int:
    return await asyncio.to_thread(add_case, *args, **kwargs)


async def get_case_async(guild_id, case_id: int) -> Optional[dict]:
    return await asyncio.to_thread(get_case, guild_id, case_id)


async def get_user_history_async(guild_id, target_id, limit: int = 10, offset: int = 0) -> tuple[list[dict], dict]:
    return await asyncio.to_thread(get_user_history, guild_id, target_id, limit, offset)


async def update_reason_async(guild_id, case_id: int, new_reason: str, updated_by: str = "") -> Optional[dict]:
    return await asyncio.to_thread(update_reason, guild_id, case_id, new_reason, updated_by)


async def get_expired_tempbans_async(now_ts: Optional[float] = None) -> list[dict]:
    return await asyncio.to_thread(get_expired_tempbans, now_ts)


async def mark_case_inactive_async(guild_id, case_id: int):
    return await asyncio.to_thread(mark_case_inactive, guild_id, case_id)


async def deactivate_active_tempbans_async(guild_id, target_id) -> int:
    return await asyncio.to_thread(deactivate_active_tempbans, guild_id, target_id)


async def mark_user_warns_inactive_async(guild_id, target_id) -> int:
    return await asyncio.to_thread(mark_user_warns_inactive, guild_id, target_id)
