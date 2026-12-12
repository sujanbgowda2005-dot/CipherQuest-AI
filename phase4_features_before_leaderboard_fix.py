
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "cipherquest.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==========================================
# HINT SYSTEM
# ==========================================

DEFAULT_HINTS = {
    "First Contact": (
        "Caesar cipher shifts each letter by a fixed number.",
        "Try shifting each encrypted letter backward by 3."
    ),
    "Mirror World": (
        "Atbash replaces letters with their alphabet opposites.",
        "A becomes Z, B becomes Y, and so on."
    ),
    "Thirteen Steps": (
        "ROT13 rotates letters through the alphabet.",
        "Move each letter forward by 13 positions."
    ),
    "Base Station": (
        "This challenge uses Base64 encoding.",
        "Decode the text using the Base64 tool in Cipher Lab."
    ),
    "Hex Hunter": (
        "Hexadecimal uses pairs of characters to represent bytes.",
        "Convert each hexadecimal byte into its ASCII character."
    ),
    "Shift Seven": (
        "This is another Caesar cipher challenge.",
        "Try shifting each letter backward by 7."
    ),
}


def seed_hints():
    conn = get_connection()

    try:
        with conn:
            challenges = conn.execute(
                "SELECT id, title FROM challenges"
            ).fetchall()

            inserted = 0

            for challenge in challenges:
                hints = DEFAULT_HINTS.get(challenge["title"])

                if not hints:
                    continue

                for number, hint_text in enumerate(hints, 1):
                    cursor = conn.execute(
                        """
                        INSERT OR IGNORE INTO challenge_hints
                        (challenge_id, hint_number,
                         hint_text, xp_penalty)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            challenge["id"],
                            number,
                            hint_text,
                            25
                        )
                    )
                    inserted += cursor.rowcount

            return inserted

    finally:
        conn.close()


def get_challenge_hints(user_id, challenge_id):
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT
                h.id,
                h.hint_number,
                h.hint_text,
                h.xp_penalty,
                CASE
                    WHEN uh.id IS NULL THEN 0
                    ELSE 1
                END AS revealed
            FROM challenge_hints h
            LEFT JOIN user_hints uh
                ON uh.hint_id = h.id
                AND uh.user_id = ?
            WHERE h.challenge_id = ?
            ORDER BY h.hint_number
            """,
            (user_id, challenge_id)
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


def reveal_hint(user_id, hint_id):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        hint = conn.execute(
            """
            SELECT
                h.id,
                h.challenge_id,
                h.hint_number,
                h.hint_text,
                h.xp_penalty
            FROM challenge_hints h
            WHERE h.id = ?
            """,
            (hint_id,)
        ).fetchone()

        if not hint:
            conn.rollback()
            return {
                "success": False,
                "message": "Hint not found."
            }

        solved = conn.execute(
            """
            SELECT 1 FROM submissions
            WHERE user_id = ?
              AND challenge_id = ?
            """,
            (user_id, hint["challenge_id"])
        ).fetchone()

        if solved:
            conn.rollback()
            return {
                "success": False,
                "message": "Challenge already solved."
            }

        attempt = conn.execute(
            """
            SELECT expires_at
            FROM challenge_attempts
            WHERE user_id = ?
              AND challenge_id = ?
              AND status = 'active'
              AND expires_at > strftime(
                  '%Y-%m-%d %H:%M:%S', 'now'
              )
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, hint["challenge_id"])
        ).fetchone()

        if not attempt:
            conn.rollback()
            return {
                "success": False,
                "message": "Start the challenge before using hints."
            }

        # Reveal hints in sequence.
        previous_unrevealed = conn.execute(
            """
            SELECT 1
            FROM challenge_hints h
            LEFT JOIN user_hints uh
                ON uh.hint_id = h.id
                AND uh.user_id = ?
            WHERE h.challenge_id = ?
              AND h.hint_number < ?
              AND uh.id IS NULL
            LIMIT 1
            """,
            (
                user_id,
                hint["challenge_id"],
                hint["hint_number"]
            )
        ).fetchone()

        if previous_unrevealed:
            conn.rollback()
            return {
                "success": False,
                "message": "Reveal the earlier hint first."
            }

        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO user_hints
                (user_id, hint_id)
            VALUES (?, ?)
            """,
            (user_id, hint_id)
        )

        conn.commit()

        return {
            "success": True,
            "already_revealed": cursor.rowcount == 0,
            "hint": hint["hint_text"],
            "penalty": hint["xp_penalty"]
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_hint_penalty(user_id, challenge_id):
    conn = get_connection()

    try:
        row = conn.execute(
            """
            SELECT COALESCE(
                SUM(h.xp_penalty), 0
            ) AS penalty
            FROM user_hints uh
            JOIN challenge_hints h
                ON h.id = uh.hint_id
            WHERE uh.user_id = ?
              AND h.challenge_id = ?
            """,
            (user_id, challenge_id)
        ).fetchone()

        return row["penalty"]

    finally:
        conn.close()


# ==========================================
# ACHIEVEMENT BADGES
# ==========================================

def update_achievements(user_id):
    conn = get_connection()

    try:
        with conn:
            solved = conn.execute(
                """
                SELECT COUNT(DISTINCT challenge_id)
                FROM submissions
                WHERE user_id = ?
                """,
                (user_id,)
            ).fetchone()[0]

            conn.execute(
                """
                INSERT OR IGNORE INTO user_achievements
                    (user_id, achievement_id)
                SELECT ?, id
                FROM achievements
                WHERE required_solves <= ?
                """,
                (user_id, solved)
            )

            return solved

    finally:
        conn.close()


def get_user_badges(user_id):
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT
                a.code,
                a.name,
                a.description,
                a.icon,
                ua.awarded_at
            FROM user_achievements ua
            JOIN achievements a
                ON a.id = ua.achievement_id
            WHERE ua.user_id = ?
            ORDER BY a.required_solves
            """,
            (user_id,)
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ==========================================
# CHALLENGE FILTERING
# ==========================================

def get_filtered_challenges(user_id, filter_type="all"):
    allowed = {
        "all", "easy", "medium", "hard",
        "solved", "unsolved"
    }

    if filter_type not in allowed:
        filter_type = "all"

    conn = get_connection()

    try:
        query = """
            SELECT
                c.id,
                c.title,
                c.difficulty,
                c.question,
                c.points,
                CASE
                    WHEN s.id IS NULL THEN 0
                    ELSE 1
                END AS solved
            FROM challenges c
            LEFT JOIN submissions s
                ON s.challenge_id = c.id
                AND s.user_id = ?
            WHERE 1 = 1
        """

        params = [user_id]

        if filter_type in {"easy", "medium", "hard"}:
            query += " AND LOWER(c.difficulty) = ?"
            params.append(filter_type)

        elif filter_type == "solved":
            query += " AND s.id IS NOT NULL"

        elif filter_type == "unsolved":
            query += " AND s.id IS NULL"

        query += " ORDER BY c.id"

        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    finally:
        conn.close()


if __name__ == "__main__":
    count = seed_hints()
    print(f"New hints inserted: {count}")
    print("Phase 4 features module initialized successfully!")
