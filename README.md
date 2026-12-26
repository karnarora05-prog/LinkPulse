# LinkPulse — Full-Stack URL Shortener

A lightweight full-stack URL shortener built with **Python, Flask, and SQLite**. Supports custom aliases, URL validation, real HTTP `302` redirects, and click tracking.

## Features
- **REST API** (`GET /api/links`, `POST /api/shorten`, `DELETE /api/links/<short_code>`)
- **Real HTTP Redirects** (`GET /<short_code>` returns `302 Found` and increments clicks)
- **Persistent Storage** using SQLite (`database.db` auto-initializes on startup)
- **Input Validation** ensuring valid `http://` or `https://` URLs and unique custom aliases

## Run Locally
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Then open `http://127.0.0.1:5000` in your browser.
