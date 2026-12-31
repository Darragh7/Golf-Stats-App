"""Create the SQLite tables used by the app.

By default this is safe to re-run: existing tables are left in place.
Pass --reset to drop and recreate tables from schema.sql (this wipes data).
"""
import argparse
import os
import sys

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

from database import init_db  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Initialise the Golf Stats SQLite database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop existing tables and recreate them from schema.sql.",
    )
    args = parser.parse_args()
    init_db(drop=args.reset)
    print("Database ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
