import pytest

from app.db import connect
from tests.test_events import EVENT


@pytest.fixture
def setup(client, login):
    admin, user = login("admin@example.com"), login("u@example.com")
    event = client.post("/api/events", json=EVENT, headers=admin).json()
    seats = lambda: client.get("/api/events", headers=user).json()[0]["seats"]
    book = lambda n: client.post(f"/api/events/{event['id']}/book", json={"tickets": n}, headers=user)
    return admin, user, book, seats


def start_event():
    with connect() as db:
        db.execute("UPDATE events SET starts_at='2000-01-01T00:00:00+00:00'")


@pytest.mark.parametrize("tickets", [0, -1, 1.5, "2", 11])
def test_invalid_ticket_counts_leave_seats_unchanged(setup, tickets):
    _, _, book, seats = setup
    assert book(tickets).status_code in (409, 422)
    assert seats() == 10


def test_book_then_cancel_once(client, setup):
    admin, user, book, seats = setup
    booking = book(3).json()
    assert (booking["total"], booking["status"], seats()) == (1500, "confirmed", 7)
    url = f"/api/bookings/{booking['id']}/cancel"
    assert client.post(url, headers=admin).status_code == 403
    assert client.post(url, headers=user).json()["status"] == "cancelled"
    assert client.post(url, headers=user).status_code == 409
    assert seats() == 10
    assert len(client.get("/api/bookings/me", headers=user).json()) == 1


def test_started_event_cannot_be_booked_or_cancelled(client, setup):
    _, user, book, _ = setup
    booking = book(1).json()
    start_event()
    assert book(1).status_code == 409
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=user).status_code == 409
