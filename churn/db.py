"""SQLite access helpers shared by the pipeline and the API."""
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("CHURN_DB", os.path.join(ROOT, "data", "churn.db"))
MODEL_DIR = os.environ.get("CHURN_MODELS", os.path.join(ROOT, "models"))


def connect(rows=False):
    """Open the database. rows=True returns dict-like rows (used by the API)."""
    folder = os.path.dirname(DB_PATH)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    conn = sqlite3.connect(DB_PATH)
    if rows:
        conn.row_factory = sqlite3.Row
    return conn
