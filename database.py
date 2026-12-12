
import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "cipherquest.db"

DB_PATH = Path(
    os.environ.get("DATABASE_PATH", str(DEFAULT_DB_PATH))
).expanduser()

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


CHALLENGES = [
    (1, "First Contact", "easy",
     "Decode KHOOR using Caesar shift 3.", "HELLO", 100),
    (2, "Mirror World", "easy",
     "Decode ZGGZXP using Atbash.", "ATTACK", 100),
    (3, "Thirteen Steps", "easy",
     "Decode FRPERG using ROT13.", "SECRET", 100),
    (4, "Base Station", "medium",
     "Decode Q1lCRVI= using Base64.", "CYBER", 150),
    (5, "Hex Hunter", "medium",
     "Decode 464c4147 from hexadecimal.", "FLAG", 150),
    (6, "Shift Seven", "medium",
     "Decode ZLJBYL using Caesar shift 7.", "SECRET", 150),
    (7, "Double Trouble", "hard",
      "Decode U09W using Base64, then ROT13.",
      "FBI", 250),
    (8, "The Hidden Key", "hard",
     "Decode 4b4559 from hexadecimal.", "KEY", 250),
    (9, "Final Cipher", "hard",
     "Decode PELCG using ROT13.", "CRYPT", 250),
]


def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS challenges (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                points INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                challenge_id INTEGER NOT NULL,
                solved_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, challenge_id),
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(challenge_id)
                    REFERENCES challenges(id)
            );
        """)

        conn.executemany("""
            INSERT OR IGNORE INTO challenges
            (id, title, difficulty, question, answer, points)
            VALUES (?, ?, ?, ?, ?, ?)
        """, CHALLENGES)


def get_user_by_email(email):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()


def get_user_by_id(user_id):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()


def create_user(username, email, password_hash):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO users
            (username, email, password_hash)
            VALUES (?, ?, ?)
        """, (username, email, password_hash))

        return cursor.lastrowid


def get_challenges():
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, title, difficulty, question, points "
            "FROM challenges ORDER BY id"
        ).fetchall()




def submit_answer(user_id, challenge_id, answer):
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")

        challenge = conn.execute(
            """
            SELECT answer, points
            FROM challenges
            WHERE id = ?
            """,
            (challenge_id,)
        ).fetchone()

        if not challenge:
            return False

        already_solved = conn.execute(
            """
            SELECT 1
            FROM submissions
            WHERE user_id = ?
              AND challenge_id = ?
            """,
            (user_id, challenge_id)
        ).fetchone()

        if already_solved:
            return False

        attempt = conn.execute(
            """
            SELECT id, expires_at
            FROM challenge_attempts
            WHERE user_id = ?
              AND challenge_id = ?
              AND status = 'active'
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, challenge_id)
        ).fetchone()

        if not attempt:
            return False

        if attempt["expires_at"] <= now:
            conn.execute(
                """
                UPDATE challenge_attempts
                SET status = 'expired'
                WHERE id = ?
                """,
                (attempt["id"],)
            )
            return False

        correct = (
            answer.strip().casefold()
            == challenge["answer"].strip().casefold()
        )

        if not correct:
            return False

        # Record the successful submission.
        conn.execute(
            """
            INSERT INTO submissions
            (user_id, challenge_id)
            VALUES (?, ?)
            """,
            (user_id, challenge_id)
        )

        # Calculate penalties for hints revealed
        # by this user for this challenge.
        penalty_row = conn.execute(
            """
            SELECT COALESCE(SUM(h.xp_penalty), 0)
                AS penalty
            FROM user_hints uh
            JOIN challenge_hints h
                ON h.id = uh.hint_id
            WHERE uh.user_id = ?
              AND h.challenge_id = ?
            """,
            (user_id, challenge_id)
        ).fetchone()

        # Do not deduct more than the challenge reward.
        penalty = min(
            int(penalty_row["penalty"]),
            int(challenge["points"])
        )

        if penalty > 0:
            conn.execute(
                """
                INSERT OR IGNORE INTO phase4_xp_adjustments
                (
                    user_id,
                    challenge_id,
                    adjustment,
                    reason
                )
                VALUES (?, ?, ?, 'hint_penalty')
                """,
                (user_id, challenge_id, -penalty)
            )

        conn.execute(
            """
            UPDATE challenge_attempts
            SET status = 'completed',
                completed_at = ?
            WHERE id = ?
            """,
            (now, attempt["id"])
        )

        return True




def get_user_stats(user_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(s.id) AS solved,

                COALESCE(SUM(c.points), 0)
                +
                COALESCE(
                    (
                        SELECT SUM(a.adjustment)
                        FROM phase4_xp_adjustments a
                        JOIN submissions completed
                            ON completed.user_id = a.user_id
                           AND completed.challenge_id = a.challenge_id
                        WHERE a.user_id = ?
                    ),
                    0
                ) AS points

            FROM submissions s
            JOIN challenges c
                ON c.id = s.challenge_id
            WHERE s.user_id = ?
            """,
            (user_id, user_id)
        ).fetchone()

        return dict(row)



def get_leaderboard():
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                u.username,
                COUNT(s.id) AS solved,
                COALESCE(SUM(c.points), 0) AS points
            FROM users u
            LEFT JOIN submissions s ON s.user_id = u.id
            LEFT JOIN challenges c ON c.id = s.challenge_id
            GROUP BY u.id
            ORDER BY points DESC, solved DESC, u.username
            LIMIT 20
        """).fetchall()
