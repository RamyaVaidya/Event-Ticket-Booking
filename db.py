"""SQLite access: schema and a per-request transaction."""
import os
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE,
  password TEXT, is_admin INTEGER);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, code TEXT UNIQUE, name TEXT,
  venue TEXT, category TEXT, starts_at TEXT, price REAL, seats INTEGER CHECK(seats >= 0));
CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users,
  event_id INTEGER REFERENCES events, tickets INTEGER, total REAL, booked_at TEXT, status TEXT);
"""


@contextmanager
def connect():
    """Commit on success, roll back on any error, always close."""
    conn = sqlite3.connect(os.getenv("DB_PATH", "tickets.db"))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init():
    with connect() as conn:
        conn.executescript(SCHEMA)
