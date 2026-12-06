import sqlite3
import json

from pathlib import Path
from contextlib import contextmanager
from src.detector import normalize_sender


DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "spoofshield.db"
)


@contextmanager
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                message TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                risk_level TEXT NOT NULL,
                indicators TEXT NOT NULL,
                folder TEXT DEFAULT 'inbox',
                flagged INTEGER DEFAULT 0,
                recommendation TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS spam_senders (
                sender TEXT PRIMARY KEY,
                reason TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id INTEGER NOT NULL,
                sender TEXT NOT NULL,
                reason TEXT,
                status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (message_id) REFERENCES messages(id)
            );

            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (message_id) REFERENCES messages(id)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)

        # Synthetic spam senders for testing
        conn.executemany("""
            INSERT OR IGNORE INTO spam_senders
            (sender, reason)
            VALUES (?, ?)
        """, [
            ("2025550101", "Synthetic spam sender"),
            ("2025550102", "Synthetic phishing sender"),
            ("2025550103", "Synthetic scam sender"),
        ])

        conn.executemany("""
            INSERT OR IGNORE INTO settings (key, value)
            VALUES (?, ?)
        """, [
            ("filtering", "standard"),
            ("notifications", "true"),
            ("large_text", "false"),
        ])


def get_spam_senders():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT sender FROM spam_senders"
        ).fetchall()

        return {
            normalize_sender(row["sender"])
            for row in rows
        }


def save_message(result):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO messages (
                sender,
                message,
                risk_score,
                risk_level,
                indicators,
                folder,
                flagged,
                recommendation
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            result["sender"],
            result["message"],
            result["risk_score"],
            result["risk_level"],
            json.dumps(result["indicators"]),
            result["folder"],
            int(result["flagged"]),
            result["recommendation"],
        ))

        return cursor.lastrowid


def serialize_message(row):
    result = dict(row)
    result["indicators"] = json.loads(result["indicators"])
    result["flagged"] = bool(result["flagged"])
    return result


def get_messages(folder=None):
    with get_connection() as conn:
        if folder:
            rows = conn.execute("""
                SELECT * FROM messages
                WHERE folder = ?
                ORDER BY id DESC
            """, (folder,)).fetchall()
        else:
            rows = conn.execute("""
                SELECT * FROM messages
                ORDER BY id DESC
            """).fetchall()

        return [serialize_message(row) for row in rows]


def get_message(message_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT * FROM messages WHERE id = ?
        """, (message_id,)).fetchone()

        return serialize_message(row) if row else None


def report_message(message_id, reason):
    with get_connection() as conn:
        message = conn.execute("""
            SELECT sender FROM messages WHERE id = ?
        """, (message_id,)).fetchone()

        if not message:
            return None

        cursor = conn.execute("""
            INSERT INTO reports (
                message_id, sender, reason
            )
            VALUES (?, ?, ?)
        """, (
            message_id,
            message["sender"],
            reason,
        ))

        return cursor.lastrowid


def get_reports():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM reports ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def unflag_message(message_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE messages
            SET flagged = 0, folder = 'inbox'
            WHERE id = ? AND flagged = 1
        """, (message_id,))

        if cursor.rowcount == 0:
            return False

        conn.execute("""
            INSERT INTO feedback (message_id, action)
            VALUES (?, 'unflagged')
        """, (message_id,))

        return True


def get_settings():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT key, value FROM settings"
        ).fetchall()

        return {
            row["key"]: row["value"]
            for row in rows
        }


def update_setting(key, value):
    allowed = {
        "filtering": {"standard", "known_only", "off"},
        "notifications": {"true", "false"},
        "large_text": {"true", "false"},
    }

    if key not in allowed or value not in allowed[key]:
        raise ValueError("Invalid setting or value.")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key)
            DO UPDATE SET value = excluded.value
        """, (key, value))

    return True


if __name__ == "__main__":
    init_db()
    print("SpoofShield database initialized successfully.")
