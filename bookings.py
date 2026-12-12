"""Booking and cancellation rules."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StrictInt

from .auth import current_user
from .db import connect
from .events import find, now

router = APIRouter(prefix="/api")

SELECT = ("SELECT b.*, e.name AS event_name, e.starts_at FROM bookings b"
          " JOIN events e ON e.id = b.event_id ")


class BookingRequest(BaseModel):
    tickets: StrictInt = Field(ge=1)


@router.post("/events/{event_id}/book", status_code=201)
def book(event_id: int, body: BookingRequest, user=Depends(current_user)):
    with connect() as db:
        event = find(db, event_id)
        if event["starts_at"] <= now():
            raise HTTPException(409, "This event has already started")
        # Conditional update so two concurrent requests cannot oversell.
        taken = db.execute("UPDATE events SET seats = seats - ? WHERE id=? AND seats >= ?",
                           (body.tickets, event_id, body.tickets))
        if not taken.rowcount:
            raise HTTPException(409, "Not enough seats available")
        cursor = db.execute("INSERT INTO bookings VALUES(NULL,?,?,?,?,?,'confirmed')",
                            (user["sub"], event_id, body.tickets, event["price"] * body.tickets, now()))
        return dict(db.execute(SELECT + "WHERE b.id=?", (cursor.lastrowid,)).fetchone())


@router.get("/bookings/me")
def mine(user=Depends(current_user)):
    with connect() as db:
        rows = db.execute(SELECT + "WHERE b.user_id=? ORDER BY b.id DESC", (user["sub"],))
        return [dict(r) for r in rows]


@router.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: int, user=Depends(current_user)):
    with connect() as db:
        row = db.execute(SELECT + "WHERE b.id=?", (booking_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Booking not found")
        if str(row["user_id"]) != user["sub"]:
            raise HTTPException(403, "You can only cancel your own booking")
        if row["starts_at"] <= now():
            raise HTTPException(409, "The event has already started")
        done = db.execute("UPDATE bookings SET status='cancelled' WHERE id=? AND status='confirmed'",
                          (booking_id,))
        if not done.rowcount:
            raise HTTPException(409, "Booking is already cancelled")
        db.execute("UPDATE events SET seats = seats + ? WHERE id=?", (row["tickets"], row["event_id"]))
        return {**dict(row), "status": "cancelled"}
