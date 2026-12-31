"""Create a demo login and synthetic sample rounds.

The demo password is read from DEMO_PASSWORD. Nothing in this file is a real
account or a real round: scores and putting numbers are made up, using the
owner's old local ranges only as a guide for realistic club golf.
"""
import os
import sys

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

from database import BASE_DIR, DATABASE
from handicap import handicap_differential

load_dotenv(os.path.join(BASE_DIR, ".env"))


DEMO_USER_ID = os.environ.get("DEMO_USER_ID", "demo")

# Extra synthetic players so course leaderboards are not a single name.
LEADERBOARD_PLAYERS = (
    ("aoife_demo", "leaderboard-demo-only"),
    ("ciaran_demo", "leaderboard-demo-only"),
)

# date, course, score, putts, one-putt %, 3-putt avoidance, avg putt distance
DEMO_ROUNDS = (
    ("2026-09-06", "Blarney", 82, 34, 38, 86, 62),
    ("2026-09-13", "Lee Valley", 79, 32, 44, 90, 68),
    ("2026-09-20", "Monkestown", 78, 30, 41, 92, 74),
    ("2026-09-27", "Cork", 86, 35, 33, 84, 58),
    ("2026-10-04", "Blarney", 80, 33, 40, 88, 66),
    ("2026-10-11", "Douglas", 81, 31, 46, 91, 71),
    ("2026-10-18", "Fota Island Resort", 84, 34, 36, 87, 64),
    ("2026-10-25", "Lee Valley", 77, 29, 48, 94, 76),
    ("2026-11-01", "Monkestown", 79, 32, 42, 89, 70),
    ("2026-11-08", "Blarney", 76, 30, 50, 93, 72),
    ("2026-11-15", "Mahon", 83, 35, 35, 85, 60),
    ("2026-11-22", "Muskerry", 85, 36, 32, 82, 55),
)

LEADERBOARD_ROUNDS = (
    ("aoife_demo", "2026-10-04", "Blarney", 78, 31, 47, 92, 73),
    ("aoife_demo", "2026-10-18", "Lee Valley", 80, 33, 39, 88, 65),
    ("aoife_demo", "2026-11-08", "Monkestown", 77, 30, 49, 94, 75),
    ("ciaran_demo", "2026-10-04", "Blarney", 84, 36, 31, 83, 57),
    ("ciaran_demo", "2026-10-25", "Cork", 88, 35, 34, 86, 61),
    ("ciaran_demo", "2026-11-15", "Lee Valley", 81, 32, 43, 90, 69),
    ("ciaran_demo", "2026-11-22", "Monkestown", 80, 33, 40, 89, 67),
)


def _connect():
    import sqlite3
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def _ensure_user(db, user_id, password):
    existing = db.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if existing is None:
        db.execute(
            "INSERT INTO users (user_id, password) VALUES (?, ?)",
            (user_id, generate_password_hash(password)),
        )


def _round_exists(db, user_id, date, course):
    row = db.execute(
        "SELECT id FROM rounds WHERE user_id = ? AND date = ? AND name = ?",
        (user_id, date, course),
    ).fetchone()
    return row is not None


def _insert_round(db, user_id, date, course, score, putts, one_putt, three_putt, avg_dist):
    if _round_exists(db, user_id, date, course):
        return
    differential = handicap_differential(score, course)
    db.execute(
        """
        INSERT INTO rounds (user_id, date, name, score, handicap)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, date, course, score, differential),
    )
    db.execute(
        """
        INSERT INTO putting_stats (
            user_id, date, puts_per_round, one_putt_percent, three_putt_avoid, avg_putt_dist
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, date, putts, one_putt, three_putt, avg_dist),
    )


def seed():
    password = os.environ.get("DEMO_PASSWORD")
    if not password:
        raise SystemExit(
            "DEMO_PASSWORD environment variable is required to seed the demo user. "
            "Set it in the environment or in a .env file next to the app."
        )

    from database import init_db
    init_db(drop=False)

    db = _connect()
    try:
        _ensure_user(db, DEMO_USER_ID, password)
        for user_id, placeholder in LEADERBOARD_PLAYERS:
            # Leaderboard-only accounts are not meant for interactive login.
            _ensure_user(db, user_id, placeholder)
        for date, course, score, putts, one_putt, three_putt, avg_dist in DEMO_ROUNDS:
            _insert_round(db, DEMO_USER_ID, date, course, score, putts, one_putt, three_putt, avg_dist)
        for user_id, date, course, score, putts, one_putt, three_putt, avg_dist in LEADERBOARD_ROUNDS:
            _insert_round(db, user_id, date, course, score, putts, one_putt, three_putt, avg_dist)
        db.commit()
    finally:
        db.close()

    print(f"Demo data ready for user '{DEMO_USER_ID}'.")


if __name__ == "__main__":
    try:
        seed()
    except SystemExit:
        raise
    except Exception as exc:
        print(f"Could not seed demo data: {exc}", file=sys.stderr)
        sys.exit(1)
