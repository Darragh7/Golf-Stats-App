from flask import g
import os
import sqlite3

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "app.db"))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            DATABASE,
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(drop=False):
    """Create tables from schema.sql. drop=True wipes existing data."""
    schema_path = os.path.join(BASE_DIR, "schema.sql")
    with open(schema_path, encoding="utf-8") as schema_file:
        schema_sql = schema_file.read()
    if not drop:
        schema_sql = schema_sql.replace("DROP TABLE IF EXISTS users;", "")
        schema_sql = schema_sql.replace("DROP TABLE IF EXISTS rounds;", "")
        schema_sql = schema_sql.replace("DROP TABLE IF EXISTS putting_stats;", "")
        schema_sql = schema_sql.replace("CREATE TABLE users", "CREATE TABLE IF NOT EXISTS users")
        schema_sql = schema_sql.replace("CREATE TABLE rounds", "CREATE TABLE IF NOT EXISTS rounds")
        schema_sql = schema_sql.replace(
            "CREATE TABLE putting_stats", "CREATE TABLE IF NOT EXISTS putting_stats"
        )
    db_dir = os.path.dirname(DATABASE)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    connection = sqlite3.connect(DATABASE)
    connection.executescript(schema_sql)
    connection.commit()
    connection.close()
