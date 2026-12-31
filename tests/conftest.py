import os
import tempfile

import pytest

# Configure the app before it is imported.
TEST_DB = os.path.join(tempfile.mkdtemp(prefix="golf-stats-tests-"), "test.db")
os.environ["DATABASE_PATH"] = TEST_DB
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["FLASK_DEBUG"] = "0"
os.environ["FLASK_TESTING"] = "1"
os.environ["WTF_CSRF_ENABLED"] = "1"

from app import app as flask_app  # noqa: E402
from database import init_db  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402
import sqlite3  # noqa: E402


@pytest.fixture
def app():
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = True
    init_db(drop=True)
    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


def _csrf_token(client, path):
    response = client.get(path)
    html = response.get_data(as_text=True)
    marker = 'name="csrf_token" type="hidden" value="'
    if marker not in html:
        marker = 'name="csrf_token" value="'
    start = html.index(marker) + len(marker)
    end = html.index('"', start)
    return html[start:end]


def create_user(user_id, password="password123"):
    connection = sqlite3.connect(TEST_DB)
    connection.execute(
        "INSERT INTO users (user_id, password) VALUES (?, ?)",
        (user_id, generate_password_hash(password)),
    )
    connection.commit()
    connection.close()


def login(client, user_id, password="password123"):
    token = _csrf_token(client, "/login")
    return client.post(
        "/login",
        data={"user_id": user_id, "password": password, "csrf_token": token},
        follow_redirects=True,
    )


def insert_round(user_id, date, course, score, handicap, putting=None):
    connection = sqlite3.connect(TEST_DB)
    connection.execute(
        """
        INSERT INTO rounds (user_id, date, name, score, handicap)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, date, course, score, handicap),
    )
    if putting:
        connection.execute(
            """
            INSERT INTO putting_stats (
                user_id, date, puts_per_round, one_putt_percent, three_putt_avoid, avg_putt_dist
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, date, *putting),
        )
    connection.commit()
    connection.close()
