
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "cipherquest.db"


def upgrade_database():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "cipherquest.db was not found. "
            "Run this script from your existing CipherQuest AI project."
        )

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        connection.execute("BEGIN")

        required_tables = {"users", "challenges", "submissions"}
        existing_tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

        missing = required_tables - existing_tables
        if missing:
            raise RuntimeError(
                f"Missing existing tables: {', '.join(sorted(missing))}"
            )

        # Challenge countdown and attempt history
        connection.execute("""
            CREATE TABLE IF NOT EXISTS challenge_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                challenge_id INTEGER NOT NULL,
                started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT NOT NULL,
                completed_at TEXT,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active', 'completed', 'expired')),
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(challenge_id) REFERENCES challenges(id)
            )
        """)

        # Hint definitions
        connection.execute("""
            CREATE TABLE IF NOT EXISTS challenge_hints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                challenge_id INTEGER NOT NULL,
                hint_number INTEGER NOT NULL,
                hint_text TEXT NOT NULL,
                xp_penalty INTEGER NOT NULL DEFAULT 25
                    CHECK(xp_penalty >= 0),
                UNIQUE(challenge_id, hint_number),
                FOREIGN KEY(challenge_id) REFERENCES challenges(id)
            )
        """)

        # Track hints revealed by each player
        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_hints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                hint_id INTEGER NOT NULL,
                revealed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, hint_id),
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(hint_id) REFERENCES challenge_hints(id)
            )
        """)

        # Achievement definitions
        connection.execute("""
            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                icon TEXT NOT NULL,
                required_solves INTEGER NOT NULL DEFAULT 0
            )
        """)

        # Achievements earned by players
        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                achievement_id INTEGER NOT NULL,
                awarded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, achievement_id),
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(achievement_id) REFERENCES achievements(id)
            )
        """)

        # Phase 4 XP ledger, separate from existing XP
        connection.execute("""
            CREATE TABLE IF NOT EXISTS phase4_xp_adjustments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                challenge_id INTEGER NOT NULL,
                adjustment INTEGER NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, challenge_id, reason),
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(challenge_id) REFERENCES challenges(id)
            )
        """)

        badges = [
            ("FIRST_FLAG", "First Flag", "Solve your first challenge", "🚩", 1),
            ("CODE_BREAKER", "Code Breaker", "Solve 3 challenges", "🔓", 3),
            ("CTF_HUNTER", "CTF Hunter", "Solve 5 challenges", "🎯", 5),
            ("CYBER_EXPERT", "Cyber Expert", "Solve 9 challenges", "🏆", 9),
        ]

        connection.executemany("""
            INSERT OR IGNORE INTO achievements
                (code, name, description, icon, required_solves)
            VALUES (?, ?, ?, ?, ?)
        """, badges)

        # Award milestone badges for previously completed challenges.
        connection.execute("""
            INSERT OR IGNORE INTO user_achievements
                (user_id, achievement_id)
            SELECT solved.user_id, a.id
            FROM (
                SELECT user_id, COUNT(DISTINCT challenge_id) AS total
                FROM submissions
                GROUP BY user_id
            ) AS solved
            JOIN achievements AS a
              ON solved.total >= a.required_solves
        """)

        connection.commit()
        print("Phase 4 database upgrade completed successfully!")

        for table in [
            "challenge_attempts",
            "challenge_hints",
            "user_hints",
            "achievements",
            "user_achievements",
            "phase4_xp_adjustments",
        ]:
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table}: {count} records")

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    upgrade_database()
