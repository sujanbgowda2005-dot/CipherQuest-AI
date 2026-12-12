
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DB_PATH = Path(__file__).resolve().parent / "cipherquest.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def utc_now_text():
    return datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


# ==========================================
# 1. HINT SYSTEM
# ==========================================

# Match hints by challenge title.
# Titles not listed here will not receive
# automatic hints.

DEFAULT_HINTS = {
    "First Contact": [
        "This challenge uses a Caesar cipher.",
        "Try shifting each letter backward by three positions."
    ],
    "Mirror World": [
        "This challenge uses the Atbash cipher.",
        "Replace each letter with its opposite in the alphabet."
    ],
    "Thirteen Steps": [
        "ROT13 is a special Caesar cipher.",
        "Shift each letter by thirteen positions."
    ],
    "Base Station": [
        "The encoded message uses Base64.",
        "Use the Base64 decoder in Cipher Lab."
    ],
    "Hex Hunter": [
        "Hexadecimal represents data using base sixteen.",
        "Convert pairs of hexadecimal digits into characters."
    ],
    "Shift Seven": [
        "This challenge uses a Caesar cipher.",
        "Try a shift value of seven."
    ],

    "Double Trouble": [
        "This challenge uses two decoding techniques. Start with Base64.",
        "After Base64 decoding, apply ROT13 to the result."
    ],

    "The Hidden Key": [
        "The encoded message is written in hexadecimal.",
        "Convert each pair of hexadecimal digits into an ASCII character."
    ],

    "Final Cipher": [
        "ROT13 shifts every alphabet letter by thirteen positions.",
        "Apply ROT13 to PELCG using the Cipher Lab."
    ],

}


def seed_hints():
    """
    Add default hints to matching challenges.
    Running this repeatedly will not duplicate hints.
    """
    conn = get_connection()

    try:
        inserted = 0

        with conn:
            challenges = conn.execute(
                "SELECT id, title FROM challenges"
            ).fetchall()

            for challenge in challenges:
                title = challenge["title"]
                hints = DEFAULT_HINTS.get(title, [])

                for number, hint_text in enumerate(hints, 1):
                    cursor = conn.execute(
                        """
                        INSERT OR IGNORE INTO challenge_hints
                        (
                            challenge_id,
                            hint_number,
                            hint_text,
                            xp_penalty
                        )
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
    """
    Return available hints and whether
    the player has already revealed them.
    """
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT
                h.id,
                h.challenge_id,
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
    """
    Reveal one hint for an active challenge.

    A hint can only be revealed when:
    - The challenge is not already solved.
    - The player has an active timer.
    - The timer has not expired.
    - Earlier hints have been revealed.

    The XP penalty is calculated when
    the challenge is successfully solved.
    """
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        hint = conn.execute(
            """
            SELECT
                id,
                challenge_id,
                hint_number,
                hint_text,
                xp_penalty
            FROM challenge_hints
            WHERE id = ?
            """,
            (hint_id,)
        ).fetchone()

        if hint is None:
            conn.rollback()
            return {
                "success": False,
                "message": "Hint not found."
            }

        challenge_id = hint["challenge_id"]

        solved = conn.execute(
            """
            SELECT 1
            FROM submissions
            WHERE user_id = ?
              AND challenge_id = ?
            """,
            (user_id, challenge_id)
        ).fetchone()

        if solved:
            conn.rollback()
            return {
                "success": False,
                "message": "Challenge already solved."
            }

        attempt = conn.execute(
            """
            SELECT id
            FROM challenge_attempts
            WHERE user_id = ?
              AND challenge_id = ?
              AND status = 'active'
              AND expires_at > ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, challenge_id, utc_now_text())
        ).fetchone()

        if attempt is None:
            conn.rollback()
            return {
                "success": False,
                "message": (
                    "Start the challenge timer "
                    "before requesting a hint."
                )
            }

        previous_hint = conn.execute(
            """
            SELECT h.id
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
                challenge_id,
                hint["hint_number"]
            )
        ).fetchone()

        if previous_hint:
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
            "penalty": hint["xp_penalty"],
            "challenge_id": challenge_id
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_hint_penalty(user_id, challenge_id):
    """
    Return the total hint penalty for
    one player and one challenge.
    """
    conn = get_connection()

    try:
        row = conn.execute(
            """
            SELECT
                COALESCE(SUM(h.xp_penalty), 0)
                    AS penalty
            FROM user_hints uh
            JOIN challenge_hints h
                ON h.id = uh.hint_id
            WHERE uh.user_id = ?
              AND h.challenge_id = ?
            """,
            (user_id, challenge_id)
        ).fetchone()

        return int(row["penalty"])

    finally:
        conn.close()


# ==========================================
# 2. CHALLENGE FILTERS
# ==========================================

def get_filtered_challenges(user_id, filter_type="all"):
    """
    Supported filters:
    all, easy, medium, hard,
    solved, unsolved.
    """
    allowed_filters = {
        "all",
        "easy",
        "medium",
        "hard",
        "solved",
        "unsolved"
    }

    if filter_type not in allowed_filters:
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
            query += """
                AND LOWER(c.difficulty) = ?
            """
            params.append(filter_type)

        elif filter_type == "solved":
            query += """
                AND s.id IS NOT NULL
            """

        elif filter_type == "unsolved":
            query += """
                AND s.id IS NULL
            """

        query += " ORDER BY c.id"

        rows = conn.execute(
            query, params
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ==========================================
# 3. ACHIEVEMENT BADGES
# ==========================================

def update_achievements(user_id):
    """
    Award milestone badges based on
    the number of solved challenges.
    """
    conn = get_connection()

    try:
        with conn:
            row = conn.execute(
                """
                SELECT COUNT(DISTINCT challenge_id)
                    AS solved
                FROM submissions
                WHERE user_id = ?
                """,
                (user_id,)
            ).fetchone()

            solved = int(row["solved"])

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
    """
    Return achievement badges earned
    by the selected player.
    """
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT
                a.code,
                a.name,
                a.description,
                a.icon,
                a.required_solves,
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


def get_all_achievements():
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT
                code,
                name,
                description,
                icon,
                required_solves
            FROM achievements
            ORDER BY required_solves
            """
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ==========================================
# 4. ENHANCED LEADERBOARD DATA
# ==========================================

def get_enhanced_leaderboard(limit=20):
    """
    Return player rankings, solved count,
    existing challenge XP, and badge count.

    Hint penalties will be integrated into
    awarded XP in the next database step.
    """
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT
                u.id AS user_id,
                u.username,

                COUNT(DISTINCT s.challenge_id)
                    AS solved,

                COALESCE(
                    SUM(c.points), 0
                ) AS points,

                (
                    SELECT COUNT(*)
                    FROM user_achievements ua
                    WHERE ua.user_id = u.id
                ) AS badge_count

            FROM users u

            LEFT JOIN submissions s
                ON s.user_id = u.id

            LEFT JOIN challenges c
                ON c.id = s.challenge_id

            GROUP BY u.id

            ORDER BY
                points DESC,
                solved DESC,
                u.username ASC

            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        result = []

        for rank, row in enumerate(rows, 1):
            player = dict(row)
            player["rank"] = rank
            result.append(player)

        return result

    finally:
        conn.close()


# ==========================================
# 5. INITIALIZATION
# ==========================================

def initialize_phase4_features():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "cipherquest.db does not exist. "
            "Check your project folder."
        )

    inserted = seed_hints()

    conn = get_connection()

    try:
        hint_count = conn.execute(
            "SELECT COUNT(*) FROM challenge_hints"
        ).fetchone()[0]

        badge_count = conn.execute(
            "SELECT COUNT(*) FROM achievements"
        ).fetchone()[0]

        users = conn.execute(
            "SELECT id FROM users"
        ).fetchall()

    finally:
        conn.close()

    for user in users:
        update_achievements(user["id"])

    print("===================================")
    print("CIPHERQUEST AI - PHASE 4")
    print("===================================")
    print(f"New hints inserted: {inserted}")
    print(f"Total hints: {hint_count}")
    print(f"Achievement definitions: {badge_count}")
    print(f"Users checked for badges: {len(users)}")
    print("Phase 4 features initialized successfully!")
    print("===================================")


if __name__ == "__main__":
    initialize_phase4_features()
