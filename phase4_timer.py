
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone

DB_PATH = Path(__file__).resolve().parent / "cipherquest.db"

DIFFICULTY_SECONDS = {
    "easy": 300,
    "medium": 600,
    "hard": 900,
}


def utc_now():
    return datetime.now(timezone.utc)


def format_time(value):
    return value.strftime("%Y-%m-%d %H:%M:%S")


def parse_time(value):
    return datetime.strptime(
        value, "%Y-%m-%d %H:%M:%S"
    ).replace(tzinfo=timezone.utc)


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def start_challenge(user_id, challenge_id):
    """
    Starts a timed challenge for a registered player.
    An active attempt is reused rather than resetting its timer.
    """

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        user = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None:
            raise ValueError("User does not exist.")

        challenge = connection.execute(
            "SELECT id, difficulty FROM challenges WHERE id = ?",
            (challenge_id,)
        ).fetchone()

        if challenge is None:
            raise ValueError("Challenge does not exist.")

        solved = connection.execute(
            """
            SELECT 1 FROM submissions
            WHERE user_id = ? AND challenge_id = ?
            """,
            (user_id, challenge_id)
        ).fetchone()

        if solved:
            connection.commit()
            return {"status": "already_solved", "remaining": 0}

        now = utc_now()

        existing = connection.execute(
            """
            SELECT * FROM challenge_attempts
            WHERE user_id = ? AND challenge_id = ?
            AND status = 'active'
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, challenge_id)
        ).fetchone()

        if existing:
            expires = parse_time(existing["expires_at"])
            remaining = max(
                0, int((expires - now).total_seconds())
            )

            if remaining > 0:
                connection.commit()
                return {
                    "status": "active",
                    "attempt_id": existing["id"],
                    "remaining": remaining,
                }

            connection.execute(
                """
                UPDATE challenge_attempts
                SET status = 'expired'
                WHERE id = ?
                """,
                (existing["id"],)
            )

        difficulty = (challenge["difficulty"] or "").lower()
        duration = DIFFICULTY_SECONDS.get(difficulty, 300)

        expires = now + timedelta(seconds=duration)

        cursor = connection.execute(
            """
            INSERT INTO challenge_attempts
            (user_id, challenge_id, started_at, expires_at, status)
            VALUES (?, ?, ?, ?, 'active')
            """,
            (
                user_id,
                challenge_id,
                format_time(now),
                format_time(expires),
            )
        )

        connection.commit()

        return {
            "status": "active",
            "attempt_id": cursor.lastrowid,
            "remaining": duration,
        }

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_remaining_time(user_id, challenge_id):
    connection = get_connection()

    try:
        attempt = connection.execute(
            """
            SELECT * FROM challenge_attempts
            WHERE user_id = ? AND challenge_id = ?
            AND status = 'active'
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, challenge_id)
        ).fetchone()

        if not attempt:
            return 0

        expires = parse_time(attempt["expires_at"])

        return max(
            0,
            int((expires - utc_now()).total_seconds())
        )
    finally:
        connection.close()


def complete_challenge(user_id, challenge_id):
    """
    Marks an active attempt as completed if time remains.

    Important: This function does not validate answers
    or award XP. The existing submission handler must
    perform those operations securely.
    """

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        attempt = connection.execute(
            """
            SELECT * FROM challenge_attempts
            WHERE user_id = ? AND challenge_id = ?
            AND status = 'active'
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, challenge_id)
        ).fetchone()

        if not attempt:
            connection.commit()
            return False

        now = utc_now()

        if parse_time(attempt["expires_at"]) <= now:
            connection.execute(
                """
                UPDATE challenge_attempts
                SET status = 'expired'
                WHERE id = ?
                """,
                (attempt["id"],)
            )
            connection.commit()
            return False

        connection.execute(
            """
            UPDATE challenge_attempts
            SET status = 'completed',
                completed_at = ?
            WHERE id = ?
            """,
            (format_time(now), attempt["id"])
        )

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
