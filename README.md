# Stubs: Event Ticket Booking System
Register, browse and search events, book and cancel tickets; admins manage events and seats.
Stack: FastAPI, SQLite, JWT, React 18 and Tailwind (loaded from CDN, no build step).

## Run
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export ADMIN_EMAIL=admin@example.com SECRET_KEY=change-me-to-a-long-random-string
# PowerShell: $env:ADMIN_EMAIL="admin@example.com"; $env:SECRET_KEY="..."
uvicorn app.main:create_app --factory --reload
```
The one server runs both backend and frontend: open http://127.0.0.1:8000 (API docs at /docs).
Registering with `ADMIN_EMAIL` creates the admin account.

## Tests
`pytest --cov=app` (latest output in `test-report.txt`). Tests were committed failing before each backend feature.

## Design notes
- Seat updates are conditional SQL, so concurrent bookings cannot oversell.
- An event with bookings cannot be deleted, which preserves booking history.
- Frontend has no automated tests.

## Screenshots
TODO

## My AI Usage
- Tool: Claude (Anthropic).
- Use: from the assessment PDF, Claude generated the backend, tests, frontend, commits and this README.
- Reflection: TODO (write in your own words).
