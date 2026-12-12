"""Application factory."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import auth, db, events, bookings


def create_app() -> FastAPI:
    db.init()
    app = FastAPI(title="Event Ticket Booking")
    app.include_router(auth.router)
    app.include_router(events.router)
    app.include_router(bookings.router)
    static = Path(__file__).parent.parent / "static"
    if static.exists():
        app.mount("/", StaticFiles(directory=static, html=True))
    return app
