import json
import sqlite3
from datetime import datetime
from pathlib import Path

from reeldrop.config import (
    DATABASE_PATH,
    DEFAULTS,
)


class Database:
    def __init__(self, path=DATABASE_PATH):
        self.path = str(path)

        Path(path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.connection = sqlite3.connect(
            self.path
        )

        self.connection.row_factory = sqlite3.Row

        self.connection.execute(
            "PRAGMA journal_mode=WAL"
        )

        self.create_tables()

    def create_tables(self):
        with self.connection:
            self.connection.executescript("""
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    title TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    path TEXT NOT NULL,
                    size INTEGER NOT NULL DEFAULT 0,
                    format TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS history_date
                ON history(created_at);
            """)

    def get_settings(self) -> dict:
        result = DEFAULTS.copy()

        rows = self.connection.execute(
            "SELECT key, value FROM settings"
        ).fetchall()

        for row in rows:
            try:
                if row["key"] in DEFAULTS:
                    result[row["key"]] = json.loads(
                        row["value"]
                    )
            except (ValueError, TypeError):
                continue

        return result

    def save_settings(self, values: dict):
        with self.connection:
            self.connection.executemany(
                """
                INSERT INTO settings(key, value)
                VALUES (?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value=excluded.value
                """,
                [
                    (key, json.dumps(value))
                    for key, value in values.items()
                    if key in DEFAULTS
                ]
            )

    def reset_settings(self):
        with self.connection:
            self.connection.execute(
                "DELETE FROM settings"
            )

    def add_history(
        self,
        url,
        title,
        path="",
        status="Tamamlandı",
        media_format="",
        metadata=None,
    ):
        file = Path(path) if path else None

        size = (
            file.stat().st_size
            if file and file.is_file()
            else 0
        )

        with self.connection:
            self.connection.execute(
                """
                INSERT INTO history (
                    url, title, filename, path, size,
                    format, status, created_at, metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    url,
                    title,
                    file.name if file else "",
                    str(file) if file else "",
                    size,
                    file.suffix[1:].upper()
                    if file else media_format,
                    status,
                    datetime.now().isoformat(
                        timespec="seconds"
                    ),
                    json.dumps(
                        metadata or {},
                        ensure_ascii=False
                    ),
                )
            )

    def history(self):
        rows = self.connection.execute(
            """
            SELECT * FROM history
            ORDER BY created_at DESC, id DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]

    def remove_history(self, record_id):
        with self.connection:
            self.connection.execute(
                "DELETE FROM history WHERE id=?",
                (record_id,)
            )

    def clear_history(self):
        with self.connection:
            self.connection.execute(
                "DELETE FROM history"
            )

    def close(self):
        self.connection.close()