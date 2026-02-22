SMTP / Email (password reset)

This app can send password-reset emails if you configure SMTP environment variables. If no SMTP settings are provided the reset token will be returned in the API response (development/demo mode).

Environment variables (set in your container or host):

- `SMTP_HOST` — SMTP server host (e.g., smtp.gmail.com)
- `SMTP_PORT` — SMTP port (default 587)
- `SMTP_USER` — SMTP username
- `SMTP_PASS` — SMTP password
- `SMTP_FROM` — From address for emails (optional)
- `APP_URL` — Public URL for reset links (optional, default http://localhost:3000)

When SMTP is configured, calling "Forgot?" will send an email to the username (treated as email in this demo). In development, the API returns the token so you can continue testing without an SMTP server.

# Fast Ai Trader

A small demo full-stack trading simulation (simulation mode) using FastAPI backend and a single static frontend file.

Quick start

1. Create a virtualenv and activate it.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app (or press Run in Replit):

```bash
python -m uvicorn main:app --reload --host=0.0.0.0 --port=3000
```

Open http://localhost:3000 in your browser.

Admin credential (pre-seeded)

- Username: Anthony Jones
- Password: Timeline@337

Files

- `main.py` — FastAPI backend, endpoints: `/api/analysis/{symbol}`, `/api/trade`, `/api/signup`, `/api/login`, `/api/logout`, `/api/me`.
- `static/index.html` — Single-file frontend UI and JS.
- `requirements.txt` — Python dependencies.
- `.replit` — run command for Replit.

Notes

- This is a demo simulation; user data and sessions are stored in memory and not persisted.
- Do not use these credentials or this backend in production.

Docker (alternative)

Build and run with Docker if you don't have Python locally:

```bash
docker build -t fast-ai-trader .
docker run --rm -p 3000:3000 fast-ai-trader
```

Or with docker-compose:

```bash
docker-compose up --build
```

Required environment variables for secure operation

- `SECRET_KEY` — required for JWT and token encryption. Use a 32+ character random secret.
- `FAIL_ON_WEAK_SECRET` — if set to `1` the app will abort startup when `SECRET_KEY` is missing or too short.
- `FASTAI_DB` — optional path to SQLite DB file (defaults to `alfa_database.db`).

Run with Docker Compose (recommended):

```bash
SECRET_KEY="$(openssl rand -hex 32)" docker compose up --build -d
```

Run tests inside the container:

```bash
docker compose build --no-cache
docker compose up -d
docker exec -i dotnet-codespaces-web-1 pytest -q
```

Persistence

This project now persists users, sessions, and trade history to `data.db` by default. To set a custom path, set the `FASTAI_DB` environment variable before running.

Example with Docker (persist DB to host):

```bash
docker-compose up --build -d
# data.db will be created inside the container; to persist on host mount a volume:
docker run --rm -p 3000:3000 -v $(pwd)/data.db:/app/data.db fast-ai-trader
```

Production (nginx TLS)

You can run a simple production setup with nginx TLS termination using the provided compose file. Generate a self-signed cert (or provide real certs) in `./certs` first:

```bash
mkdir -p certs
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout certs/server.key -out certs/server.crt -subj '/CN=localhost'
```

Then start with:

```bash
docker-compose -f docker-compose.prod.yml up --build -d
```

This will expose HTTP (80) and HTTPS (443) on the host and proxy requests to the Fast Ai Trader app.

If you want to persist the SQLite DB on the host, stop the compose and run the container with a bind mount in place of the `data-volume` or copy `/var/lib/docker/volumes` as appropriate.


Improvements applied

- Passwords are hashed with `bcrypt` (via `passlib`).
- Admin endpoints: `/api/admin/users` (list users) and `/api/admin/revoke` (revoke sessions).
- Frontend exposes basic admin controls when an admin signs in.

Next improvements you can request:
- Add unit tests and a CI workflow.
- Add charts and improved UI for trade performance.
	- A basic Chart.js performance chart was added to the frontend showing recent payouts and amounts.

	Session expiry and cleanup

	- Sessions now expire after 24 hours by default (controlled with `FASTAI_SESSION_TTL` seconds).
	- Expired sessions are removed on new session creation and can be cleaned manually via the admin UI or `/api/admin/cleanup`.

	- You can rotate/refresh a session token via `POST /api/refresh` (the frontend has a "Refresh Session" button).

- Add password reset and email verification flows.

