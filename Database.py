
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = os.environ.get(
    "DB_PATH",
    "data/prsocial.db"
)

Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)


def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                active INTEGER DEFAULT 1,
                created_at TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def get_accounts():
    with connect() as db:
        rows = db.execute(
            "SELECT * FROM accounts ORDER BY id"
        ).fetchall()
        return [dict(row) for row in rows]


def add_account(username):
    username = username.strip().lstrip("@")

    if not username:
        return False, "Username tidak boleh kosong."

    with connect() as db:
        count = db.execute(
            "SELECT COUNT(*) FROM accounts"
        ).fetchone()[0]

        if count >= 10:
            return False, "Maksimal 10 akun."

        try:
            db.execute(
                """
                INSERT INTO accounts
                (username, active, created_at)
                VALUES (?, 1, ?)
                """,
                (
                    username,
                    datetime.now(timezone.utc).isoformat()
                )
            )
            return True, "Akun berhasil ditambahkan."

        except sqlite3.IntegrityError:
            return False, "Username sudah terdaftar."


def remove_account(account_id):
    with connect() as db:
        db.execute(
            "DELETE FROM accounts WHERE id = ?",
            (int(account_id),)
        )


def log_event(category, detail):
    with connect() as db:
        db.execute(
            """
            INSERT INTO events (category, detail, created_at)
            VALUES (?, ?, ?)
            """,
            (
                category,
                str(detail)[:2000],
                datetime.now(timezone.utc).isoformat()
            )
        )


def get_events(limit=50):
    with connect() as db:
        rows = db.execute(
            """
            SELECT * FROM events
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(limit),)
        ).fetchall()

        return [dict(row) for row in rows]


init_db()
