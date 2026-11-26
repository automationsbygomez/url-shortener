"""A URL shortener web app built with Flask.

Run it:
    pip install flask
    python app.py
    # open http://127.0.0.1:5000
"""

import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, g, jsonify, redirect, render_template, request

app = Flask(__name__)
DATABASE = Path(__file__).parent / "urls.db"


def get_db() -> sqlite3.Connection:
    """Open one database connection per request (stored on Flask's `g`)."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exception=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create the table if it doesn't exist yet. Safe to call every start."""
    with sqlite3.connect(DATABASE) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS links (
                code       TEXT PRIMARY KEY,
                url        TEXT NOT NULL,
                created    TEXT NOT NULL,
                hits       INTEGER NOT NULL DEFAULT 0
            )
            """
        )


ALPHABET = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def make_code(length: int = 6) -> str:
    """A short random code.

    `secrets` is used instead of `random` so codes are not guessable, and the
    alphabet excludes look-alike characters (0/O, 1/l/I) so codes are readable.
    """
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def is_valid_url(url: str) -> bool:
    """Basic validation: must start with http:// or https:// and have a dot."""
    return url.startswith(("http://", "https://")) and "." in url.split("//")[1]


@app.route("/", methods=["GET", "POST"])
def index():
    short_url = None
    error = None

    if request.method == "POST":
        url = request.form.get("url", "").strip()

        if not is_valid_url(url):
            error = "Please enter a full URL starting with http:// or https://"
        else:
            db = get_db()
            # Reuse the existing code if this URL was shortened before.
            existing = db.execute("SELECT code FROM links WHERE url = ?", (url,)).fetchone()

            if existing:
                code = existing["code"]
            else:
                code = make_code()
                while db.execute("SELECT 1 FROM links WHERE code = ?", (code,)).fetchone():
                    code = make_code()  # collision: try again

                db.execute(
                    "INSERT INTO links (code, url, created) VALUES (?, ?, ?)",
                    (code, url, datetime.now().isoformat(timespec="seconds")),
                )
                db.commit()

            short_url = request.host_url.rstrip("/") + "/" + code

    links = get_db().execute(
        "SELECT code, url, created, hits FROM links ORDER BY created DESC LIMIT 20"
    ).fetchall()

    return render_template("index.html", short_url=short_url, error=error, links=links)


@app.route("/<code>")
def follow(code: str):
    """Look up a code, count the click, and redirect the visitor."""
    db = get_db()
    row = db.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()

    if row is None:
        return render_template("not_found.html", code=code), 404

    db.execute("UPDATE links SET hits = hits + 1 WHERE code = ?", (code,))
    db.commit()
    return redirect(row["url"], code=302)


@app.route("/api/shorten", methods=["POST"])
def api_shorten():
    """A JSON API endpoint, so the project is usable from other code."""
    payload = request.get_json(silent=True) or {}
    url = (payload.get("url") or "").strip()

    if not is_valid_url(url):
        return jsonify({"error": "invalid url"}), 400

    db = get_db()
    code = make_code()
    db.execute(
        "INSERT INTO links (code, url, created) VALUES (?, ?, ?)",
        (code, url, datetime.now().isoformat(timespec="seconds")),
    )
    db.commit()

    return jsonify({"short_url": request.host_url.rstrip("/") + "/" + code, "code": code}), 201


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
