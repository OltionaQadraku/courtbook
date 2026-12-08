import sqlite3
from contextlib import asynccontextmanager
from datetime import date, datetime, time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.database import COURTS, connect, init_db

OPENING_HOUR = 8
CLOSING_HOUR = 22


class BookingRequest(BaseModel):
    court_id: int
    date: date
    hour: int
    member_name: str = Field(pattern=r"\S")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Court Booking", lifespan=lifespan)


@app.post("/bookings", status_code=201)
def create_booking(booking: BookingRequest):
    if booking.court_id not in COURTS:
        raise HTTPException(404, f"Court {booking.court_id} does not exist")
    if not OPENING_HOUR <= booking.hour < CLOSING_HOUR:
        raise HTTPException(400, f"Courts can be booked from {OPENING_HOUR}:00 to {CLOSING_HOUR}:00")
    if datetime.combine(booking.date, time(booking.hour)) < datetime.now():
        raise HTTPException(400, "Cannot book a time in the past")

    try:
        with connect() as connection:
            cursor = connection.execute(
                "INSERT INTO bookings (court_id, date, hour, member_name) VALUES (?, ?, ?, ?)",
                (booking.court_id, booking.date.isoformat(), booking.hour, booking.member_name),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "This court is already booked for that hour")

    return {"id": cursor.lastrowid, **booking.model_dump(mode="json")}


@app.get("/bookings")
def list_bookings(date: date):
    with connect() as connection:
        rows = connection.execute(
            "SELECT id, court_id, date, hour, member_name FROM bookings WHERE date = ? ORDER BY hour, court_id",
            (date.isoformat(),),
        ).fetchall()
    return [dict(row) for row in rows]


@app.delete("/bookings/{booking_id}", status_code=204)
def cancel_booking(booking_id: int):
    with connect() as connection:
        deleted = connection.execute("DELETE FROM bookings WHERE id = ?", (booking_id,)).rowcount
    if deleted == 0:
        raise HTTPException(404, f"Booking {booking_id} does not exist")
