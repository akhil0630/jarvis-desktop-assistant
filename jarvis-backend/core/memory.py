import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parent.parent / "jarvis.db"


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    """Safely adds a column to an existing SQLite table if it does not exist yet."""
    cols = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    """Creates notes and chat_history tables and migrates user_id if missing."""
    with _get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                sender TEXT NOT NULL,
                text TEXT NOT NULL,
                action TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        # Auto-migrate existing single-user tables without losing data
        _ensure_column(conn, "notes", "user_id", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(conn, "chat_history", "user_id", "INTEGER NOT NULL DEFAULT 1")
        conn.commit()


# --- Notes CRUD (Scoped by user_id) ---

def save_note(content: str, user_id: int = 1) -> int:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO notes (user_id, content, created_at) VALUES (?, ?, ?)",
            (user_id, content.strip(), now),
        )
        conn.commit()
        return cursor.lastrowid


def get_all_notes(user_id: int = 1) -> list[dict]:
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT id, content, created_at FROM notes WHERE user_id = ? ORDER BY id ASC",
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def remove_note(note_id: int, user_id: int = 1) -> bool:
    with _get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM notes WHERE id = ? AND user_id = ?",
            (note_id, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0


# --- Chat History CRUD (Scoped by user_id) ---

def log_message(
    sender: str,
    text: str,
    action: str | None = None,
    user_id: int = 1,
    session_id: int | None = None,
) -> None:
    now = datetime.now().strftime("%I:%M %p").lstrip("0")
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (user_id, session_id, sender, text, action, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, session_id, sender, text, action, now),
        )
        conn.commit()

def get_recent_history(limit: int = 40, user_id: int = 1) -> list[dict]:
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT sender, text, action, created_at AS time
            FROM (
                SELECT id, sender, text, action, created_at
                FROM chat_history
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]
def init_db() -> None:
    """Creates notes, chat_sessions, and chat_history tables and migrates missing columns."""
    with _get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                session_id INTEGER,
                sender TEXT NOT NULL,
                text TEXT NOT NULL,
                action TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        _ensure_column(conn, "notes", "user_id", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(conn, "chat_history", "user_id", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(conn, "chat_history", "session_id", "INTEGER")
        conn.commit()


def clear_history(user_id: int = 1) -> None:
    with _get_connection() as conn:
        conn.execute("DELETE FROM chat_history WHERE user_id = ?", (user_id,))
        conn.commit()
# --- ChatGPT-Style Sessions CRUD ---

def create_session(user_id: int, title: str = "New Chat") -> dict:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with _get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO chat_sessions (user_id, title, created_at) VALUES (?, ?, ?)",
            (user_id, title[:50], now),
        )
        conn.commit()
        return {"id": cur.lastrowid, "title": title[:50], "created_at": now}


def get_sessions(user_id: int) -> list[dict]:
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at FROM chat_sessions WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def update_session_title(session_id: int, user_id: int, title: str) -> None:
    with _get_connection() as conn:
        conn.execute(
            "UPDATE chat_sessions SET title = ? WHERE id = ? AND user_id = ? AND title = 'New Chat'",
            (title[:45], session_id, user_id),
        )
        conn.commit()


def delete_session(session_id: int, user_id: int) -> bool:
    with _get_connection() as conn:
        conn.execute("DELETE FROM chat_history WHERE session_id = ? AND user_id = ?", (session_id, user_id))
        cur = conn.execute("DELETE FROM chat_sessions WHERE id = ? AND user_id = ?", (session_id, user_id))
        conn.commit()
        return cur.rowcount > 0


def get_session_messages(session_id: int, user_id: int) -> list[dict]:
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT sender, text, action, created_at AS time
            FROM chat_history
            WHERE session_id = ? AND user_id = ?
            ORDER BY id ASC
            """,
            (session_id, user_id),
        ).fetchall()
        return [dict(row) for row in rows]