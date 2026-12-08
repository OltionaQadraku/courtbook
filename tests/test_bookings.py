from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app

TOMORROW = (date.today() + timedelta(days=1)).isoformat()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        yield client


def book(client, court_id=1, day=TOMORROW, hour=10, member_name="Ana"):
    return client.post(
        "/bookings",
        json={"court_id": court_id, "date": day, "hour": hour, "member_name": member_name},
    )


def test_book_a_court(client):
    response = book(client)
    assert response.status_code == 201
    assert response.json()["court_id"] == 1


def test_same_court_and_hour_cannot_be_booked_twice(client):
    book(client)
    response = book(client, member_name="Ben")
    assert response.status_code == 409


def test_other_court_at_same_hour_is_free(client):
    book(client, court_id=1)
    assert book(client, court_id=2).status_code == 201


def test_simultaneous_requests_give_only_one_booking(client):
    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(lambda _: book(client), range(10)))
    codes = sorted(r.status_code for r in responses)
    assert codes == [201] + [409] * 9


def test_unknown_court(client):
    response = book(client, court_id=4)
    assert response.status_code == 404
    assert "does not exist" in response.json()["detail"]


@pytest.mark.parametrize("hour", [7, 22, -1, 30])
def test_hour_outside_opening_times(client, hour):
    response = book(client, hour=hour)
    assert response.status_code == 400
    assert "8:00 to 22:00" in response.json()["detail"]


def test_time_in_the_past(client):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    response = book(client, day=yesterday)
    assert response.status_code == 400
    assert "past" in response.json()["detail"]


def test_invalid_date_format(client):
    assert book(client, day="tomorrow").status_code == 422


@pytest.mark.parametrize("member_name", ["", "   "])
def test_member_name_is_required(client, member_name):
    assert book(client, member_name=member_name).status_code == 422


def test_list_shows_only_bookings_of_that_day(client):
    day_after = (date.today() + timedelta(days=2)).isoformat()
    book(client, hour=10)
    book(client, hour=9, court_id=3)
    book(client, day=day_after)

    bookings = client.get("/bookings", params={"date": TOMORROW}).json()

    assert [(b["hour"], b["court_id"]) for b in bookings] == [(9, 3), (10, 1)]


def test_cancel_frees_the_hour(client):
    booking_id = book(client).json()["id"]

    assert client.delete(f"/bookings/{booking_id}").status_code == 204
    assert client.get("/bookings", params={"date": TOMORROW}).json() == []
    assert book(client, member_name="Ben").status_code == 201


def test_cancel_unknown_booking(client):
    assert client.delete("/bookings/999").status_code == 404


def test_bookings_survive_restart(client):
    book(client)
    with TestClient(app) as restarted:
        bookings = restarted.get("/bookings", params={"date": TOMORROW}).json()
    assert len(bookings) == 1