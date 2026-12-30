import sqlite3
import string
import random
from flask import Flask, jsonify, redirect, render_template, request

app = Flask(__name__)
DB_PATH = "database.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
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


def generate_code(length=6):
    chars = string.ascii_letters + string.digits
    return "".join(random.choice(chars) for _ in range(length))


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/links", methods=["GET"])
def get_links():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, short_code, original_url, clicks, created_at FROM links ORDER BY id DESC"
        ).fetchall()
    return jsonify([dict(r) for r in rows]), 200


@app.route("/api/shorten", methods=["POST"])
def shorten_url():
    data = request.get_json(silent=True) or {}
    original_url = (data.get("url") or "").strip()
    custom_alias = (data.get("alias") or "").strip()

    if not original_url:
        return jsonify({"error": "Please enter a URL to shorten."}), 400
    if not original_url.startswith(("http://", "https://")):
        original_url = "https://" + original_url

    short_code = custom_alias if custom_alias else generate_code()
    if not all(c.isalnum() or c in "-_" for c in short_code):
        return jsonify({"error": "Alias can only use letters, numbers, hyphens, or underscores."}), 400

    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO links (short_code, original_url) VALUES (?, ?)",
                (short_code, original_url),
            )
    except sqlite3.IntegrityError:
        return jsonify({"error": "That custom alias is already taken."}), 409

    return jsonify({
        "short_code": short_code,
        "original_url": original_url,
        "clicks": 0
    }), 201


@app.route("/api/links/<int:link_id>", methods=["DELETE"])
def delete_link(link_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM links WHERE id = ?", (link_id,))
    if cursor.rowcount == 0:
        return jsonify({"error": "Link not found."}), 404
    return jsonify({"message": "Deleted."}), 200


@app.route("/<short_code>")
def redirect_to_url(short_code):
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, original_url FROM links WHERE short_code = ?",
            (short_code,),
        ).fetchone()
        if not row:
            return "Short link not found.", 404
        conn.execute("UPDATE links SET clicks = clicks + 1 WHERE id = ?", (row["id"],))
    return redirect(row["original_url"], code=302)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
