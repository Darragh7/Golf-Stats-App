import sqlite3

from handicap import handicap_differential
from tests.conftest import TEST_DB, _csrf_token, create_user, insert_round, login


def test_handicap_differential_maths():
    # Blarney: rating 71, slope 100. (80 - 71) * 113 / 100 = 10.17 -> 10.2
    assert handicap_differential(80, "Blarney") == 10.2
    # Monkestown: rating 71, slope 94. (78 - 71) * 113 / 94 = 8.414... -> 8.4
    assert handicap_differential(78, "Monkestown") == 8.4
    # Lee Valley: rating 70, slope 99. (76 - 70) * 113 / 99 = 6.848... -> 6.8
    assert handicap_differential(76, "Lee Valley") == 6.8
    assert handicap_differential(80, "Unknown Course") is None


def test_user_scoping_for_history_update_delete_and_stats(client):
    create_user("alice")
    create_user("bob")
    insert_round("alice", "2026-10-04", "Blarney", 80, 10.2, putting=(33, 40, 88, 66))
    insert_round("bob", "2026-10-04", "Blarney", 90, 21.5, putting=(40, 20, 70, 40))
    insert_round("bob", "2026-11-01", "Cork", 92, 20.7, putting=(38, 22, 72, 42))

    login(client, "alice")

    history_token = _csrf_token(client, "/round_history")
    history = client.post(
        "/round_history",
        data={
            "csrf_token": history_token,
            "start_date": "2026-10-01",
            "end_date": "2026-11-30",
            "see_rounds": "See Rounds:",
        },
    )
    history_html = history.get_data(as_text=True)
    assert "Blarney" in history_html
    assert "2026-11-01" not in history_html
    assert ">90<" not in history_html
    assert ">92<" not in history_html

    update_token = _csrf_token(client, "/update")
    client.post(
        "/update",
        data={
            "csrf_token": update_token,
            "dateSelect": "2026-10-04",
            "newScore": "76",
            "newPuttStat1": "30",
            "newPuttStat2": "50",
            "newPuttStat3": "93",
            "newPuttStat4": "72",
            "update_round": "Update Round",
        },
        follow_redirects=True,
    )

    delete_token = _csrf_token(client, "/delete")
    client.post(
        "/delete",
        data={
            "csrf_token": delete_token,
            "dateDelete": "2026-11-01",
            "delete_round": "Delete Round",
        },
        follow_redirects=True,
    )

    stats_token = _csrf_token(client, "/stats")
    stats = client.post(
        "/stats",
        data={
            "csrf_token": stats_token,
            "start_date_one": "2026-10-01",
            "end_date_one": "2026-11-30",
            "see_stats": "See Stats:",
        },
    )
    assert stats.status_code == 200

    connection = sqlite3.connect(TEST_DB)
    connection.row_factory = sqlite3.Row
    alice_round = connection.execute(
        "SELECT score, handicap FROM rounds WHERE user_id = ? AND date = ?",
        ("alice", "2026-10-04"),
    ).fetchone()
    bob_same_day = connection.execute(
        "SELECT score FROM rounds WHERE user_id = ? AND date = ?",
        ("bob", "2026-10-04"),
    ).fetchone()
    bob_later = connection.execute(
        "SELECT score FROM rounds WHERE user_id = ? AND date = ?",
        ("bob", "2026-11-01"),
    ).fetchone()
    alice_putts = connection.execute(
        "SELECT puts_per_round FROM putting_stats WHERE user_id = ?",
        ("alice",),
    ).fetchone()
    bob_putts = connection.execute(
        "SELECT puts_per_round FROM putting_stats WHERE user_id = ? AND date = ?",
        ("bob", "2026-10-04"),
    ).fetchone()
    connection.close()

    assert alice_round["score"] == 76
    assert alice_round["handicap"] == 5.6
    assert bob_same_day["score"] == 90
    assert bob_later["score"] == 92
    assert alice_putts["puts_per_round"] == 30
    assert bob_putts["puts_per_round"] == 40


def test_stats_date_filter_uses_end_date(client):
    create_user("alice")
    insert_round("alice", "2026-09-06", "Blarney", 82, 12.4, putting=(20, 10, 50, 10))
    insert_round("alice", "2026-10-04", "Blarney", 80, 10.2, putting=(30, 40, 90, 70))
    insert_round("alice", "2026-11-08", "Blarney", 76, 5.6, putting=(40, 70, 99, 90))
    login(client, "alice")

    token = _csrf_token(client, "/stats")
    response = client.post(
        "/stats",
        data={
            "csrf_token": token,
            "start_date_one": "2026-10-01",
            "end_date_one": "2026-10-31",
            "see_stats": "See Stats:",
        },
    )
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Stats Plot" in html

    # The filtered window contains only the 4 October round, so the chart
    # averages must match that round rather than the September/November ones.
    from app import _putting_averages

    with client.application.app_context():
        averages = _putting_averages("alice", "2026-10-01", "2026-10-31")
    assert averages["sample_size"] == 1
    assert averages["puts_per_round_avg"] == 30
    assert averages["one_putt_percent_avg"] == 40


def test_main_pages_render(client):
    create_user("demo")
    insert_round("demo", "2026-10-04", "Blarney", 80, 10.2, putting=(33, 40, 88, 66))

    public_pages = ["/", "/index", "/login", "/register"]
    for path in public_pages:
        response = client.get(path)
        assert response.status_code == 200, path

    login(client, "demo")
    private_pages = [
        "/",
        "/enter_round",
        "/stats",
        "/round_history",
        "/leaderboard",
        "/delete",
        "/update",
    ]
    for path in private_pages:
        response = client.get(path)
        assert response.status_code == 200, path
        assert b"csrf_token" in response.data or path == "/"


def test_csrf_required_on_login(client):
    create_user("demo")
    response = client.post(
        "/login",
        data={"user_id": "demo", "password": "password123"},
        follow_redirects=True,
    )
    html = response.get_data(as_text=True)
    assert response.status_code in {200, 400}
    assert "Login" in html
    assert "CSRF" in html or "csrf" in html.lower()
    home = client.get("/")
    assert b"Log out" not in home.data


def test_leaderboard_shows_usernames_and_highlights_current_user(client):
    create_user("alice")
    create_user("bob")
    insert_round("alice", "2026-10-04", "Blarney", 80, 10.2, putting=(33, 40, 88, 66))
    insert_round("bob", "2026-10-11", "Blarney", 76, 5.6, putting=(30, 50, 93, 72))
    insert_round("bob", "2026-11-01", "Cork", 92, 20.7, putting=(38, 22, 72, 42))
    login(client, "alice")

    token = _csrf_token(client, "/leaderboard")
    response = client.post(
        "/leaderboard",
        data={
            "csrf_token": token,
            "name": "Blarney",
            "view_leaderboard": "View Leaderboard:",
        },
    )
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Rank" in html
    assert "Player" in html
    assert "alice" in html
    assert "bob" in html
    assert "80" in html
    assert "76" in html
    assert "2026-10-04" in html
    assert "10.2" in html
    assert "5.6" in html
    assert "2026-11-01" not in html
    assert ">92<" not in html
    assert "is-you" in html
    assert "password" not in html.lower()
    assert "pbkdf2" not in html
