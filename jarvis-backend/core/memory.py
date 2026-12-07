import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parent.parent / "jarvis.db"


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Creates notes and chat_history tables if they do not exist."""
    with _get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                text TEXT NOT NULL,
                action TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


# --- Notes CRUD ---

def save_note(content: str) -> int:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO notes (content, created_at) VALUES (?, ?)",
            (content.strip(), now),
        )
        conn.commit()
        return cursor.lastrowid


def get_all_notes() -> list[dict]:
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT id, content, created_at FROM notes ORDER BY id ASC"
        ).fetchall()
        return [dict(row) for row in rows]


def remove_note(note_id: int) -> bool:
    with _get_connection() as conn:
        cursor = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        conn.commit()
        return cursor.rowcount > 0


# --- Chat History CRUD ---

def log_message(sender: str, text: str, action: str | None = None) -> None:
    now = datetime.now().strftime("%I:%M %p").lstrip("0")
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (sender, text, action, created_at) VALUES (?, ?, ?, ?)",
            (sender, text, action, now),
        )
        conn.commit()


def get_recent_history(limit: int = 40) -> list[dict]:
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT sender, text, action, created_at AS time
            FROM (
                SELECT id, sender, text, action, created_at
                FROM chat_history
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def clear_history() -> None:
    with _get_connection() as conn:
        conn.execute("DELETE FROM chat_history")
        conn.commit()