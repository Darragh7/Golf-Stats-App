from flask import Flask, render_template, request, redirect, url_for, g, session
from database import get_db, close_db, init_db, BASE_DIR, DATABASE
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash
from forms import RegistrationForm, LoginForm, EnterRound, ViewHistory, Leaderboard, ViewStats, DeleteRounds, UpdateRounds
from functools import wraps
from handicap import COURSE_RATINGS, SLOPE_RATINGS, handicap_differential
from dotenv import load_dotenv
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np
import os


load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
app.teardown_appcontext(close_db)

debug_enabled = os.environ.get("FLASK_DEBUG", "").strip().lower() in {"1", "true", "yes", "on"}
app.config["DEBUG"] = debug_enabled
app.config["TESTING"] = os.environ.get("FLASK_TESTING", "").strip().lower() in {"1", "true", "yes", "on"}

secret_key = os.environ.get("SECRET_KEY")
if not secret_key:
    if app.config["DEBUG"] or app.config["TESTING"]:
        secret_key = "dev-only-insecure-secret-key"
    else:
        raise RuntimeError(
            "SECRET_KEY environment variable is required when debug is off. "
            "Set SECRET_KEY in the environment or in a .env file next to the app."
        )

app.config["SECRET_KEY"] = secret_key
app.config["WTF_CSRF_ENABLED"] = True
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_FILE_DIR"] = os.path.join(BASE_DIR, "flask_session")
os.makedirs(app.config["SESSION_FILE_DIR"], exist_ok=True)
os.makedirs(app.static_folder, exist_ok=True)
Session(app)


@app.before_request
def logged_in_user():
    g.user = session.get("user_id", None)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login", next=request.url))
        return view(*args, **kwargs)
    return wrapped_view


def _safe_next_page(next_page):
    if next_page and next_page.startswith("/") and not next_page.startswith("//"):
        return next_page
    return url_for("index")


def _user_rounds(user_id):
    db = get_db()
    return db.execute(
        """
        SELECT name, date, score, handicap
        FROM rounds
        WHERE user_id = ?
        ORDER BY date DESC, id DESC;
        """,
        (user_id,),
    ).fetchall()


def _as_date_string(value):
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


@app.route("/")
@app.route("/index")
def index():
    recent_rounds = []
    round_count = 0
    best_differential = None
    if g.user:
        db = get_db()
        recent_rounds = db.execute(
            """
            SELECT name, date, score, handicap
            FROM rounds
            WHERE user_id = ?
            ORDER BY date DESC, id DESC
            LIMIT 5;
            """,
            (g.user,),
        ).fetchall()
        summary = db.execute(
            """
            SELECT COUNT(*) AS round_count, MIN(handicap) AS best_differential
            FROM rounds
            WHERE user_id = ?;
            """,
            (g.user,),
        ).fetchone()
        round_count = summary["round_count"]
        best_differential = summary["best_differential"]
    return render_template(
        "index.html",
        recent_rounds=recent_rounds,
        round_count=round_count,
        best_differential=best_differential,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        user_id = form.user_id.data
        password = form.password.data
        message = "Account created successfully!"
        db = get_db()
        possible_clashing_user = db.execute(
            """
            SELECT *
            FROM users
            WHERE user_id = ?;
            """,
            (user_id,),
        ).fetchone()
        if possible_clashing_user is not None:
            form.user_id.errors.append(
                "User id already taken , choose another!")
        else:
            db.execute(
                """
                INSERT INTO users (user_id, password)
                VALUES (?,?);
                """,
                (user_id, generate_password_hash(password)),
            )
            db.commit()
            return redirect(url_for("login") + "?message=" + message)
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    message = request.args.get("message")
    if form.validate_on_submit():
        user_id = form.user_id.data
        password = form.password.data
        db = get_db()
        possible_clashing_user = db.execute(
            """
            SELECT *
            FROM users
            WHERE user_id = ?;
            """,
            (user_id,),
        ).fetchone()
        if possible_clashing_user is None:
            form.user_id.errors.append("User does not exist!")
        elif not check_password_hash(possible_clashing_user["password"], password):
            form.password.errors.append("Incorrect Password!")
        else:
            session.clear()
            session["user_id"] = user_id
            next_page = request.args.get("next")
            if not next_page:
                next_page = url_for("index")
            else:
                next_page = _safe_next_page(next_page)
            return redirect(next_page)
    return render_template("login.html", form=form, message=message)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/enter_round", methods=["GET", "POST"])
@login_required
def enterRound():
    form = EnterRound()
    user_id = g.user
    score = form.score.data
    handicap = ""
    if form.validate_on_submit():
        db = get_db()
        name = form.name.data
        date = _as_date_string(form.date.data)
        calculated = handicap_differential(score, name)
        if calculated is not None:
            handicap = calculated
            db.execute(
                """
                INSERT INTO rounds (user_id, date, name, score, handicap)
                VALUES (?, ?, ?, ?, ?);
                """,
                (user_id, date, name, score, handicap),
            )
            db.commit()
            db.execute(
                """
                INSERT INTO putting_stats (user_id, date, puts_per_round, one_putt_percent, three_putt_avoid, avg_putt_dist)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (
                    user_id,
                    date,
                    form.puttStat1.data,
                    form.puttStat2.data,
                    form.puttStat3.data,
                    form.puttStat4.data,
                ),
            )
            db.commit()
    return render_template("enterRound.html", handicap=handicap, form=form)


def _putting_averages(user_id, start_date=None, end_date=None):
    db = get_db()
    if start_date and end_date:
        stats = db.execute(
            """
            SELECT puts_per_round, one_putt_percent, three_putt_avoid, avg_putt_dist
            FROM putting_stats
            WHERE user_id = ? AND date BETWEEN ? AND ?;
            """,
            (user_id, start_date, end_date),
        ).fetchall()
    else:
        stats = db.execute(
            """
            SELECT puts_per_round, one_putt_percent, three_putt_avoid, avg_putt_dist
            FROM putting_stats
            WHERE user_id = ?;
            """,
            (user_id,),
        ).fetchall()
    if not stats:
        return None
    return {
        "puts_per_round_avg": float(np.mean([row["puts_per_round"] for row in stats])),
        "one_putt_percent_avg": float(np.mean([row["one_putt_percent"] for row in stats])),
        "three_putt_avoid_avg": float(np.mean([row["three_putt_avoid"] for row in stats])),
        "avg_putt_dist_avg": float(np.mean([row["avg_putt_dist"] for row in stats])),
        "sample_size": len(stats),
    }


def _save_radar_chart(user_stats):
    categories = [
        "Putts Per Round",
        "One Putt Percentage",
        "Three Putt Avoidance",
        "Average Distance of Putts Made",
    ]
    mav_stats = [28, 46, 97, 77]
    plotted_user = list(user_stats)
    label_placement = np.linspace(start=0, stop=2 * np.pi, num=len(mav_stats) + 1)
    mav_stats.append(mav_stats[0])
    plotted_user.append(plotted_user[0])

    fig = plt.figure(figsize=(6.2, 5.0), facecolor="#ffffff")
    ax = fig.add_subplot(111, polar=True)
    ax.set_facecolor("#f7f5f0")
    ax.plot(label_placement, mav_stats, color="#1f4d3a", linewidth=2.2, label="Maverick")
    ax.fill(label_placement, mav_stats, color="#1f4d3a", alpha=0.12)
    ax.plot(label_placement, plotted_user, color="#b0893e", linewidth=2.2, label="You")
    ax.fill(label_placement, plotted_user, color="#b0893e", alpha=0.16)
    ax.set_thetagrids(np.degrees(label_placement[:-1]), labels=categories, fontsize=9, color="#1c2822")
    ax.set_ylim(0, 110)
    ax.tick_params(axis="y", labelsize=8, colors="#5c675f")
    ax.grid(color="#d8d0c2", linewidth=0.8)
    ax.spines["polar"].set_color("#d8d0c2")
    ax.legend(loc="upper right", bbox_to_anchor=(1.18, 1.12), frameon=False)

    plot_path = os.path.join(app.static_folder, "plot.png")
    fig.savefig(plot_path, bbox_inches="tight", dpi=140)
    plt.close(fig)
    return "plot.png"


@app.route("/stats", methods=["GET", "POST"])
@login_required
def stats():
    form = ViewStats()
    plot_filename = None
    averages = None
    error = None
    puts_per_round_avg = 0
    one_putt_percent_avg = 0
    three_putt_avoid_avg = 0
    avg_putt_dist_avg = 0

    if form.validate_on_submit():
        start_date = _as_date_string(form.start_date_one.data)
        end_date = _as_date_string(form.end_date_one.data)
        averages = _putting_averages(g.user, start_date, end_date)
        if averages is None:
            error = "No putting stats entered during this period yet !"
    elif request.method == "GET":
        averages = _putting_averages(g.user)

    if averages:
        puts_per_round_avg = averages["puts_per_round_avg"]
        one_putt_percent_avg = averages["one_putt_percent_avg"]
        three_putt_avoid_avg = averages["three_putt_avoid_avg"]
        avg_putt_dist_avg = averages["avg_putt_dist_avg"]
        plot_filename = _save_radar_chart(
            [
                puts_per_round_avg,
                one_putt_percent_avg,
                three_putt_avoid_avg,
                avg_putt_dist_avg,
            ]
        )

    return render_template(
        "stats.html",
        plot_filename=plot_filename,
        form=form,
        error=error,
        puts_per_round_avg=puts_per_round_avg,
        one_putt_percent_avg=one_putt_percent_avg,
        three_putt_avoid_avg=three_putt_avoid_avg,
        avg_putt_dist_avg=avg_putt_dist_avg,
        averages=averages,
    )


@app.route("/round_history", methods=["GET", "POST"])
@login_required
def roundHistory():
    form = ViewHistory()
    if form.validate_on_submit():
        db = get_db()
        user_id = g.user
        start_date = _as_date_string(form.start_date.data)
        end_date = _as_date_string(form.end_date.data)
        round_history = db.execute(
            """
            SELECT name, name AS course_name, date, score, handicap
            FROM rounds
            WHERE date BETWEEN ? AND ? AND user_id = ?
            ORDER BY date DESC;
            """,
            (start_date, end_date, user_id),
        ).fetchall()
        if not round_history:
            return render_template(
                "roundHistory.html",
                form=form,
                error="No rounds entered during this period yet !",
            )

        return render_template(
            "roundHistory.html",
            round_history=round_history,
            form=form,
        )
    return render_template("roundHistory.html", form=form)


@app.route("/leaderboard", methods=["GET", "POST"])
@login_required
def leaderboard():
    form = Leaderboard()
    leaderboard = ""
    selected_course = None
    if form.validate_on_submit():
        db = get_db()
        selected_course = form.name.data
        leaderboard = db.execute(
            """
            SELECT user_id, date, score, handicap, name
            FROM rounds
            WHERE name = ?
            ORDER BY score ASC, date ASC;
            """,
            (form.name.data,),
        ).fetchall()
    return render_template(
        "leaderboard.html",
        form=form,
        leaderboard=leaderboard,
        selected_course=selected_course,
    )


@app.route("/delete", methods=["GET", "POST"])
@login_required
def deleteRounds():
    form = DeleteRounds()
    db = get_db()
    message = None
    error = None
    if form.validate_on_submit():
        date = _as_date_string(form.dateDelete.data)
        existing = db.execute(
            """
            SELECT id FROM rounds
            WHERE date = ? AND user_id = ?;
            """,
            (date, g.user),
        ).fetchall()
        if not existing:
            error = "No round found on that date for your account."
        else:
            db.execute(
                """
                DELETE FROM rounds
                WHERE date = ? AND user_id = ?;
                """,
                (date, g.user),
            )
            db.execute(
                """
                DELETE FROM putting_stats
                WHERE date = ? AND user_id = ?;
                """,
                (date, g.user),
            )
            db.commit()
            message = "Round deleted."
    round_history = _user_rounds(g.user)
    return render_template(
        "delete.html",
        round_history=round_history,
        form=form,
        message=message,
        error=error,
    )


@app.route("/update", methods=["GET", "POST"])
@login_required
def updateRounds():
    form = UpdateRounds()
    db = get_db()
    message = None
    error = None
    if form.validate_on_submit():
        date = _as_date_string(form.dateSelect.data)
        existing = db.execute(
            """
            SELECT id, name FROM rounds
            WHERE date = ? AND user_id = ?;
            """,
            (date, g.user),
        ).fetchall()
        if not existing:
            error = "No round found on that date for your account."
        else:
            for row in existing:
                new_handicap = handicap_differential(form.newScore.data, row["name"])
                db.execute(
                    """
                    UPDATE rounds
                    SET score = ?, handicap = ?
                    WHERE id = ? AND user_id = ?;
                    """,
                    (form.newScore.data, new_handicap, row["id"], g.user),
                )
            db.execute(
                """
                UPDATE putting_stats
                SET puts_per_round = ?, one_putt_percent = ?, three_putt_avoid = ?, avg_putt_dist = ?
                WHERE date = ? AND user_id = ?;
                """,
                (
                    form.newPuttStat1.data,
                    form.newPuttStat2.data,
                    form.newPuttStat3.data,
                    form.newPuttStat4.data,
                    date,
                    g.user,
                ),
            )
            db.commit()
            message = "Round updated."
    round_history = _user_rounds(g.user)
    return render_template(
        "update.html",
        round_history=round_history,
        form=form,
        message=message,
        error=error,
    )


# Imported by tests that still expect the original dictionaries on the app module.
courseRate_dict = COURSE_RATINGS
slope_dict = SLOPE_RATINGS

if not app.config["TESTING"]:
    init_db(drop=False)
