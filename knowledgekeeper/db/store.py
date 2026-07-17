import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class Store:
    def __init__(self, db_path: str):
        self._path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS sync_state "
                "(connector TEXT PRIMARY KEY, last_sync TEXT)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS run_history "
                "(id INTEGER PRIMARY KEY AUTOINCREMENT, connector TEXT, "
                "ran_at TEXT, items_pulled INTEGER, signals_found INTEGER)"
            )

    def get_last_sync(self, connector: str) -> datetime | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT last_sync FROM sync_state WHERE connector=?", (connector,)
            ).fetchone()
        if row is None:
            return None
        return datetime.fromisoformat(row[0])

    def set_last_sync(self, connector: str, ts: datetime) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO sync_state (connector, last_sync) VALUES (?,?)",
                (connector, ts.isoformat()),
            )

    def record_run(self, connector: str, items_pulled: int, signals_found: int) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO run_history (connector, ran_at, items_pulled, signals_found) "
                "VALUES (?,?,?,?)",
                (connector, datetime.now(timezone.utc).isoformat(), items_pulled, signals_found),
            )

    def get_health(self) -> dict:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT connector, items_pulled, signals_found FROM run_history "
                "ORDER BY id DESC"
            ).fetchall()
        seen, health = set(), {}
        for connector, items, signals in rows:
            if connector not in seen:
                health[connector] = {
                    "last_items_pulled": items,
                    "last_signals_found": signals,
                }
                seen.add(connector)
        return health
