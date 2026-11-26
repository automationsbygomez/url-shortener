# Shortly — URL Shortener

A full web app: paste a long URL, get a short one, and every click is counted.
Built with **Flask** and **SQLite**, no external services.

## Run it

```bash
pip install flask
python app.py
# open http://127.0.0.1:5000
```

## Features
- Shorten any URL to a random 6-character code (no look-alike characters like 0/O or 1/l)
- Click tracking — each visit increments a hit counter
- Reuses the same short code if you shorten the same URL twice
- Recent links table with hit counts
- Custom 404 page for unknown codes
- A JSON API so other programs can use it

## JSON API

```bash
curl -X POST http://127.0.0.1:5000/api/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://github.com/yourname"}'
```

```json
{"short_url": "http://127.0.0.1:5000/aB3xK9", "code": "aB3xK9"}
```

## How it works
- `secrets.token_urlsafe()` generates unguessable codes — sequential IDs
  (`/1`, `/2`, `/3`) would let anyone enumerate every link in the system.
- One SQLite connection per request, stored on Flask's `g` object and closed in
  `teardown_appcontext`. This avoids the classic "database is locked" bug.
- `CREATE TABLE IF NOT EXISTS` runs at startup, so the database self-initialises.
- Redirects use HTTP `302` so the click is always re-checked.

## What I learned
- Building a Flask app with routes, templates and form handling.
- Parameterised SQL queries (`?` placeholders) — never f-string SQL, which is
  how SQL injection happens.
- Distinguishing GET (read) from POST (change data).
- Returning a proper status code (`201` for created, `404` for missing).
