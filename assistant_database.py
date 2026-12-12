
from database import get_connection


def init_assistant_db():
    """Create assistant tables without changing existing data."""
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS assistant_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS
                idx_assistant_messages_user
            ON assistant_messages(user_id, id);
        """)


def save_message(user_id, role, content):
    """Save a user or assistant message."""
    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role.")

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message cannot be empty.")

    if len(content) > 5000:
        raise ValueError("Message is too long.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO assistant_messages
                (user_id, role, content)
            VALUES (?, ?, ?)
            """,
            (user_id, role, content.strip())
        )
        return cursor.lastrowid


def get_chat_history(user_id, limit=50):
    """Retrieve recent messages in chronological order."""
    limit = max(1, min(int(limit), 100))

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, role, content, created_at
            FROM assistant_messages
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit)
        ).fetchall()

    return [dict(row) for row in reversed(rows)]


def clear_chat_history(user_id):
    """Delete only the selected user's assistant messages."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            DELETE FROM assistant_messages
            WHERE user_id = ?
            """,
            (user_id,)
        )
        return cursor.rowcount
