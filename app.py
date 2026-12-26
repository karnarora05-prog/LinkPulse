import sqlite3
import string
import random
from urllib.parse import urlparse
from flask import Flask, request, jsonify, redirect, render_template

app = Flask(__name__)
DB_PATH = "database.db"


def get_db():
    """Opens a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Creates the 'links' table if it doesn't already exist."""
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                clicks INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def is_valid_url(url: str) -> bool:
    """Checks that the URL starts with http:// or https:// and has a domain."""
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def generate_short_code(length: int = 6) -> str:
    """Generates a random 6-character alphanumeric code."""
    chars = string.ascii_letters + string.digits
    return "".join(random.choices(chars, k=length))


@app.route("/")
def home():
    """Serves the dashboard UI from templates/index.html."""
    return render_template("index.html")


@app.route("/api/links", methods=["GET"])
def get_links():
    """Returns all saved links as JSON, newest first."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT short_code, original_url, clicks, created_at FROM links ORDER BY id DESC"
        ).fetchall()

    base_url = request.host_url
    links = [
        {
            "short_code": row["short_code"],
            "short_url": f"{base_url}{row['short_code']}",
            "original_url": row["original_url"],
            "clicks": row["clicks"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
    return jsonify(links), 200


@app.route("/api/shorten", methods=["POST"])
def shorten_url():
    """Validates a long URL, stores it with a short code, and returns JSON."""
    data = request.get_json(silent=True) or {}
    original_url = (data.get("url") or "").strip()
    custom_alias = (data.get("custom_alias") or "").strip()

    if not is_valid_url(original_url):
        return jsonify({"error": "Please enter a valid URL starting with http:// or https://"}), 400

    with get_db() as conn:
        if custom_alias:
            exists = conn.execute(
                "SELECT 1 FROM links WHERE short_code = ?", (custom_alias,)
            ).fetchone()
            if exists:
                return jsonify({"error": "That custom alias is already in use."}), 409
            short_code = custom_alias
        else:
            short_code = generate_short_code()
            while conn.execute(
                "SELECT 1 FROM links WHERE short_code = ?", (short_code,)
            ).fetchone():
                short_code = generate_short_code()

        conn.execute(
            "INSERT INTO links (short_code, original_url) VALUES (?, ?)",
            (short_code, original_url),
        )

    return jsonify({
        "short_code": short_code,
        "short_url": f"{request.host_url}{short_code}",
        "original_url": original_url,
        "clicks": 0,
    }), 201


@app.route("/api/links/<short_code>", methods=["DELETE"])
def delete_link(short_code):
    """Deletes a link by its short code."""
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM links WHERE short_code = ?", (short_code,))
    if cursor.rowcount == 0:
        return jsonify({"error": "Link not found"}), 404
    return jsonify({"message": "Deleted"}), 200


@app.route("/<short_code>")
def redirect_to_original(short_code):
    """Looks up the short code, increments click count, and returns an HTTP 302 redirect."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT original_url FROM links WHERE short_code = ?", (short_code,)
        ).fetchone()

        if not row:
            return jsonify({"error": "Short link not found"}), 404

        conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE short_code = ?", (short_code,)
        )

    return redirect(row["original_url"], code=302)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
