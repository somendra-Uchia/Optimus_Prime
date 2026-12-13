import os
import sqlite3
from datetime import datetime
from typing import Optional

# Path to the SQLite database file (inside Data folder)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "Data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "optimus_instructions.db")


def _get_connection() -> sqlite3.Connection:
    """Create a SQLite connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize the database and tables if they don't exist."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS instructions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL,
                result TEXT
            )
            """
        )
        conn.commit()


def _cleanup_old(max_rows: int = 1000) -> None:
    """
    Keep the instructions table bounded.
    Deletes the oldest rows so that only the newest `max_rows` remain.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        # Count total rows
        cur.execute("SELECT COUNT(*) AS cnt FROM instructions")
        row = cur.fetchone()
        total = row["cnt"] if row else 0

        # Nothing to do if within limit
        if total <= max_rows:
            return

        # Compute cutoff id: keep newest `max_rows` by id
        offset = total - max_rows
        cur.execute(
            """
            DELETE FROM instructions
            WHERE id IN (
                SELECT id FROM instructions
                ORDER BY id ASC
                LIMIT ?
            )
            """,
            (offset,),
        )
        conn.commit()


def log_instruction(text: str, result: Optional[str] = None) -> None:
    """
    Store a single instruction in the database.

    - text: full command / instruction
    - result: optional result/summary (can be filled later if needed)

    The table is automatically kept small by deleting older rows.
    """
    if not text:
        return

    init_db()
    created_at = datetime.now().isoformat()

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO instructions (text, created_at, result)
            VALUES (?, ?, ?)
            """,
            (text, created_at, result),
        )
        conn.commit()

    # After inserting, cleanup old data so DB never grows too big
    _cleanup_old(max_rows=1000)


def clear_all_instructions() -> None:
    """
    Delete all stored instructions.
    Can be called if you ever want to completely reset the memory.
    """
    if not os.path.exists(DB_PATH):
        return

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM instructions")
        conn.commit()

