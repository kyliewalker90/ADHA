from __future__ import annotations

import sqlite3
from contextlib import closing
import logging
from datetime import datetime, timezone
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('activity', 'error', 'install')),
  message TEXT NOT NULL
);
"""


class LogStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._path = path
        with closing(self._connect()) as conn, conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def add(self, kind: str, message: str) -> None:
        logging.log(logging.ERROR if kind == "error" else logging.INFO, "%s: %s", kind, message)
        if kind == "connection":
            kind = "activity"
            message = "[connection] " + message
        if kind not in {"activity", "error", "install"}:
            kind = "error"
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._connect()) as conn, conn:
            conn.execute("INSERT INTO events (created_at, kind, message) VALUES (?, ?, ?)", (stamp, kind, message))

    def recent(self, limit: int = 200) -> list[sqlite3.Row]:
        with closing(self._connect()) as conn, conn:
            return list(conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)))

    def clear(self) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute("DELETE FROM events")
