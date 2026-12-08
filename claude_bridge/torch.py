# SPDX-License-Identifier: MIT
"""
SessionTorch -- cross-host mutex for a single active Claude Bridge session.

Generalized from BACH's ``fackel.py`` ("Fackel" = torch): guarantees that
only one host at a time runs a given named session, using a small SQLite
table as the shared lock. Whoever last asked for the torch gets it (a
"force takeover" model, deliberately -- the loser notices at its next
heartbeat and should stop). A stale holder (no heartbeat within
``timeout_seconds``) is treated as if it never held the torch.

Unlike ``fackel.py`` this does not hardcode a path into BACH's ``bach.db``;
the caller supplies any SQLite path (default: a local file next to the
caller's config).
"""

from __future__ import annotations

import socket
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Tuple


def _now_iso() -> str:
    return datetime.now().isoformat()


@dataclass
class SessionTorch:
    """One torch per ``(db_path, session_type)`` pair."""

    db_path: Path
    session_type: str = "bridge"
    heartbeat_interval_seconds: int = 60
    timeout_seconds: int = 300

    def __post_init__(self) -> None:
        self.db_path = Path(self.db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_table()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def _ensure_table(self) -> None:
        conn = self._conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS session_torch (
                session_type TEXT PRIMARY KEY,
                holder TEXT NOT NULL,
                user_id TEXT,
                acquired_at TEXT NOT NULL,
                heartbeat_at TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.commit()
        conn.close()

    @staticmethod
    def holder_name() -> str:
        """Identifier for 'this process' -- defaults to the hostname."""
        return socket.gethostname()

    def acquire(self, holder: Optional[str] = None, user_id: str = "user") -> Tuple[bool, str]:
        """Acquire (or force-take-over) the torch. Always succeeds unless a
        database error occurs -- there is no polite queueing, matching the
        BACH original: the most recent request wins, and the previous
        holder is expected to notice via a failed heartbeat."""
        holder = holder or self.holder_name()
        now = _now_iso()
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT holder, heartbeat_at, is_active FROM session_torch WHERE session_type = ?",
                (self.session_type,),
            ).fetchone()

            if row is None:
                conn.execute(
                    "INSERT INTO session_torch (session_type, holder, user_id, acquired_at, heartbeat_at, is_active) "
                    "VALUES (?, ?, ?, ?, ?, 1)",
                    (self.session_type, holder, user_id, now, now),
                )
                conn.commit()
                return True, "torch acquired"

            prev_holder, last_heartbeat, is_active = row
            conn.execute(
                "UPDATE session_torch SET holder = ?, heartbeat_at = ?, acquired_at = ?, is_active = 1 "
                "WHERE session_type = ?",
                (holder, now, now, self.session_type),
            )
            conn.commit()

            if prev_holder == holder or not is_active:
                return True, "torch renewed" if is_active else "torch reactivated"

            last_dt = datetime.fromisoformat(last_heartbeat)
            timed_out = datetime.now() - last_dt > timedelta(seconds=self.timeout_seconds)
            return True, (
                f"torch taken over (previous holder {prev_holder} timed out)"
                if timed_out
                else f"torch force-taken from {prev_holder}"
            )
        finally:
            conn.close()

    def heartbeat(self, holder: Optional[str] = None) -> bool:
        """Refresh the heartbeat timestamp. Returns False if this process no
        longer holds the torch (someone else took it over)."""
        holder = holder or self.holder_name()
        conn = self._conn()
        try:
            cur = conn.execute(
                "UPDATE session_torch SET heartbeat_at = ? "
                "WHERE session_type = ? AND holder = ? AND is_active = 1",
                (_now_iso(), self.session_type, holder),
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def release(self, holder: Optional[str] = None) -> bool:
        holder = holder or self.holder_name()
        conn = self._conn()
        try:
            cur = conn.execute(
                "UPDATE session_torch SET is_active = 0 WHERE session_type = ? AND holder = ?",
                (self.session_type, holder),
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def current_holder(self) -> Optional[str]:
        """Returns the active holder's name, or None if free/expired."""
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT holder, heartbeat_at FROM session_torch WHERE session_type = ? AND is_active = 1",
                (self.session_type,),
            ).fetchone()
        finally:
            conn.close()
        if not row:
            return None
        holder, last_heartbeat = row
        if datetime.now() - datetime.fromisoformat(last_heartbeat) > timedelta(seconds=self.timeout_seconds):
            return None
        return holder

    def is_mine(self, holder: Optional[str] = None) -> bool:
        """True if this process currently holds an active, non-expired torch.
        On a database error, fails open (True) -- matches the original
        ``check_fackel_mine`` behaviour: prefer to keep running rather than
        self-terminate on a transient DB hiccup."""
        holder = holder or self.holder_name()
        try:
            return self.current_holder() == holder
        except Exception:
            return True
