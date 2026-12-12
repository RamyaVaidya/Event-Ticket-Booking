"""Event management and search."""
import sqlite3
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, Field, StrictInt

from .auth import admin_user, current_user
from .db import connect

router = APIRouter(prefix="/api/events", dependencies=[Depends(current_user)])
ADMIN = [Depends(admin_user)]


class Event(BaseModel):
    code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    venue: str = Field(min_length=1)
    category: str = Field(min_length=1)
    starts_at: AwareDatetime
    price: float = Field(ge=0)
    seats: StrictInt = Field(ge=0)

    def row(self) -> dict:
        utc = self.starts_at.astimezone(timezone.utc).isoformat(timespec="seconds")
        return {**self.model_dump(), "starts_at": utc}


class Seats(BaseModel):
    seats: StrictInt = Field(ge=1)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def find(db, event_id: int) -> dict:
    row = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Event not found")
    return dict(row)


def save(sql: str, event: Event, event_id: int | None = None) -> dict:
    try:
        with connect() as db:
            if event_id:
                find(db, event_id)
            cursor = db.execute(sql, {**event.row(), "id": event_id})
            return find(db, event_id or cursor.lastrowid)
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"Event code '{event.code}' already exists")


@router.post("", status_code=201, dependencies=ADMIN)
def create(event: Event):
    return save("INSERT INTO events VALUES(NULL,:code,:name,:venue,:category,:starts_at,:price,:seats)", event)


@router.put("/{event_id}", dependencies=ADMIN)
def update(event_id: int, event: Event):
    return save("UPDATE events SET code=:code,name=:name,venue=:venue,category=:category,"
                "starts_at=:starts_at,price=:price,seats=:seats WHERE id=:id", event, event_id)


@router.get("/search")
def search(name: str = "", venue: str = "", category: str = "", date_from: date | None = None,
           date_to: date | None = None, min_price: float = 0, max_price: float = 1e12):
    sql = ("SELECT * FROM events WHERE starts_at > ? AND instr(lower(name), ?) >= (? != '')"
           " AND instr(lower(venue), ?) >= (? != '') AND (? = '' OR lower(category) = ?)"
           " AND substr(starts_at,1,10) BETWEEN ? AND ? AND price BETWEEN ? AND ? ORDER BY starts_at")
    n, v, c = name.lower(), venue.lower(), category.lower()
    args = (now(), n, n, v, v, c, c, str(date_from or date.min), str(date_to or date.max), min_price, max_price)
    with connect() as db:
        return [dict(r) for r in db.execute(sql, args)]


@router.get("")
def upcoming():
    return search()


@router.post("/{event_id}/add-seats", dependencies=ADMIN)
def add_seats(event_id: int, body: Seats):
    with connect() as db:
        db.execute("UPDATE events SET seats = seats + ? WHERE id=?", (body.seats, event_id))
        return find(db, event_id)


@router.delete("/{event_id}", status_code=204, dependencies=ADMIN)
def delete(event_id: int):
    try:
        with connect() as db:
            find(db, event_id)
            db.execute("DELETE FROM events WHERE id=?", (event_id,))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Event has bookings and cannot be deleted")
