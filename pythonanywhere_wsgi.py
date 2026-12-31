"""Sample WSGI entry point for PythonAnywhere.

On the Web tab, either point the app at this file or paste its contents into
the WSGI configuration file PythonAnywhere creates for the site.

Debug stays off here even if a local .flaskenv still has FLASK_DEBUG=True.
"""
import os
import sys

project_home = os.path.dirname(os.path.abspath(__file__))
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ["FLASK_DEBUG"] = "0"
os.environ.setdefault("MPLBACKEND", "Agg")

from dotenv import load_dotenv

load_dotenv(os.path.join(project_home, ".env"))

from app import app as application
