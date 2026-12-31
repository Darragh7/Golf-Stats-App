# Deploy on PythonAnywhere (free tier)

These steps deploy the `live-demo` branch. Replace `YOURUSERNAME` with your PythonAnywhere username.

## 1. Clone the live-demo branch

Open a Bash console on PythonAnywhere:

```bash
cd ~
git clone -b live-demo https://github.com/Darragh7/Golf-Stats-App.git
cd Golf-Stats-App
```

If the repo is already cloned:

```bash
cd ~/Golf-Stats-App
git fetch origin
git checkout live-demo
git pull origin live-demo
```

## 2. Create a virtualenv and install dependencies

Python 3.10 or newer is required. Python 3.10, 3.11, 3.12 and 3.13 all work with the pinned requirements.

```bash
mkvirtualenv --python=/usr/bin/python3.10 golf-stats
pip install -r requirements.txt
```

Use `python3.11`, `python3.12` or `python3.13` instead if you prefer. The Web tab Python version must match the virtualenv.

## 3. Create the environment file

```bash
cd ~/Golf-Stats-App
cp .env.example .env
nano .env
```

Set at least:

```
SECRET_KEY=a-long-random-string
FLASK_DEBUG=0
DEMO_USER_ID=demo
DEMO_PASSWORD=choose-a-demo-password
```

`.env` is gitignored. Do not commit it. Debug must stay off in production.

Generate a secret with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## 4. Initialise the database and seed the demo user

```bash
workon golf-stats
cd ~/Golf-Stats-App
python init_db.py
python seed_demo.py
```

`init_db.py` creates tables if they do not exist. It does not wipe data unless you pass `--reset`.

The demo login is the `DEMO_USER_ID` / `DEMO_PASSWORD` pair from `.env`. Extra synthetic players (`aoife_demo`, `ciaran_demo`) exist only so course leaderboards have more than one name.

## 5. Create the web app

1. Open the **Web** tab.
2. Add a new web app, choose **Manual configuration**, and pick the same Python version as the virtualenv.
3. In **Virtualenv**, enter `golf-stats` (or the full path `/home/YOURUSERNAME/.virtualenvs/golf-stats`).
4. In **Code**, set the source directory to `/home/YOURUSERNAME/Golf-Stats-App`.
5. Open the WSGI configuration file linked on the Web tab and replace its contents with the snippet below. Change `YOURUSERNAME` first.

```python
import os
import sys

project_home = "/home/YOURUSERNAME/Golf-Stats-App"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ["FLASK_DEBUG"] = "0"
os.environ.setdefault("MPLBACKEND", "Agg")

from dotenv import load_dotenv
load_dotenv(os.path.join(project_home, ".env"))

from app import app as application
```

The repo also contains `pythonanywhere_wsgi.py`, which does the same thing using the directory that file lives in.

## 6. Static files and reload

On the Web tab, add a static files mapping if you want PythonAnywhere to serve CSS and images directly:

- URL: `/static/`
- Directory: `/home/YOURUSERNAME/Golf-Stats-App/static/`

Then click **Reload**.

The live site is `https://YOURUSERNAME.pythonanywhere.com`. Log in with the demo user from `.env`.

## 7. Updating the live demo later

```bash
workon golf-stats
cd ~/Golf-Stats-App
git pull origin live-demo
pip install -r requirements.txt
python init_db.py
python seed_demo.py
```

Then reload the web app. `seed_demo.py` is safe to re-run: it skips rounds that are already present.

## Notes

- Free web apps sleep and must be reloaded from the Web tab if they expire.
- `SECRET_KEY` is required when debug is off. The app refuses to start without it.
- matplotlib uses the non-GUI `Agg` backend, which is required on PythonAnywhere.
- The SQLite file is `app.db` next to `app.py`, resolved from the application directory.
