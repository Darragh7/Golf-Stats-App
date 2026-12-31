# Golf Stats App

A Flask web app for golfers around Cork to log their rounds, calculate a handicap differential for each round, track putting statistics over time, and compare scores on per-course leaderboards.

Built as part of a university web development module.

---

## Features

- **Accounts:** register and log in with a user ID and password. Passwords are stored as salted hashes (Werkzeug's `generate_password_hash`), and pages that need a login redirect to `/login`.
- **Enter a round** (`/enter_round`): pick one of 9 Cork-area courses and enter your score, date and four putting stats:
  - putts per round
  - one-putt %
  - three-putt avoidance
  - average distance of putts made
- **Handicap differential:** each round's differential is calculated as `(score − course rating) × 113 / slope rating`. Course and slope ratings are hard-coded per course.
- **Round history** (`/round_history`): your rounds (course, date, score, differential) between two dates.
- **Putting stats chart** (`/stats`): a matplotlib radar chart comparing your average putting stats with a fixed set of reference values (labelled "Maverick").
- **Course leaderboards** (`/leaderboard`): all recorded rounds on a chosen course, lowest score first, with the player's username, date and differential. Your own rows are highlighted.
- **Update or delete a round** (`/update`, `/delete`): edit or remove a round by its date. These actions, and the stats query, only touch the logged-in user's rows.

## Tech stack

- **Backend:** Python, Flask, Flask-Session (filesystem sessions), Flask-WTF / WTForms (forms, validation and CSRF)
- **Database:** SQLite via Python's built-in `sqlite3`
- **Charts:** matplotlib (Agg backend) and NumPy
- **Frontend:** Jinja2 templates in `templates/` and CSS / images in `static/`

## Project structure

```
Golf-Stats-App/
├── app.py                     # Flask app: config, auth, all routes and handicap/stats logic
├── database.py                # SQLite helpers; DB path is resolved next to the app
├── forms.py                   # Flask-WTF form classes for each page
├── handicap.py                # Course ratings and handicap differential maths
├── schema.sql                 # Creates the users, rounds and putting_stats tables
├── init_db.py                 # Create tables (use --reset to wipe)
├── seed_demo.py               # Create the demo user and synthetic sample rounds
├── pythonanywhere_wsgi.py     # Sample WSGI file for PythonAnywhere
├── templates/                 # Original pages and wording, restyled as a card-based UI
├── static/                    # styles.css and Mav.png (plot.png is generated at runtime)
├── tests/                     # pytest suite
├── DEPLOY.md                  # PythonAnywhere steps for the live-demo branch
├── .flaskenv                  # FLASK_APP / FLASK_DEBUG for `flask run` (debug off)
├── .env.example               # SECRET_KEY and demo login placeholders
├── requirements.txt
└── README.md
```

## Getting started

Python 3.10 or newer.

```bash
git clone https://github.com/Darragh7/Golf-Stats-App.git
cd Golf-Stats-App

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env: set SECRET_KEY and DEMO_PASSWORD. Leave FLASK_DEBUG=0 unless you
# are debugging locally.

python init_db.py
python seed_demo.py

flask run                        # reads FLASK_APP=app.py from .flaskenv
```

Then open http://127.0.0.1:5000 and log in with the demo user from `.env`.

`schema.sql` starts with `DROP TABLE IF EXISTS`, so `python init_db.py --reset` wipes all existing data.

## Demo login

`python seed_demo.py` creates:

- a demo account (`DEMO_USER_ID`, default `demo`) whose password comes from `DEMO_PASSWORD`
- a handful of synthetic rounds across several Cork courses
- two extra synthetic players so the leaderboards are populated

The seed data is made up. It is not copied from any real account.

## Tests

```bash
source .venv/bin/activate
pytest
```

The suite covers handicap differential maths, user scoping, the stats date filter, CSRF on login, leaderboard usernames, and a smoke test that each main page renders.

## Environment variables

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Required when debug is off. Used for sessions and CSRF. |
| `FLASK_DEBUG` | Off by default. Set to `1` only for local debugging. Production must keep this off. |
| `DEMO_USER_ID` | Demo account name. Defaults to `demo`. |
| `DEMO_PASSWORD` | Demo account password. Required by `seed_demo.py`. |
| `DATABASE_PATH` | Optional override for the SQLite file. Defaults to `app.db` next to the app. |

Copy `.env.example` to `.env` for local use. `.env` is gitignored.

## Deploy

See [DEPLOY.md](DEPLOY.md) for exact PythonAnywhere steps from the `live-demo` branch.

## Data model

Defined in `schema.sql`:

| Table | Columns | Purpose |
|---|---|---|
| `users` | `user_id` (PK, text), `password` (hashed) | Accounts |
| `rounds` | `id` (PK), `user_id`, `date`, `name` (course), `score`, `handicap` | One row per round, with its handicap differential |
| `putting_stats` | `id` (PK), `user_id`, `date`, `puts_per_round`, `one_putt_percent`, `three_putt_avoid`, `avg_putt_dist` | Putting stats entered with each round |

Course and slope ratings live in `handicap.py`, not in the database.

## Fixes in this branch

- Restored the original pages and wording, then restyled them as a modern card-based interface
- Leaderboards show each player's username and highlight the logged-in user's rows
- `SECRET_KEY` is read from the environment; debug is off by default
- Update, delete and stats only read or change the logged-in user's rounds
- The stats query uses both the start date and the end date
- CSRF protection is on for every form
- Demo seed command, pytest suite, and PythonAnywhere WSGI / deploy notes

## Future work

- Calculate a full handicap index from recent differentials, not just per-round differentials
- Move course and slope ratings into a database table

## Author

**Darragh O'Keeffe**: [darragh7.github.io](https://darragh7.github.io) · [GitHub @Darragh7](https://github.com/Darragh7)
