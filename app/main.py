import sqlite3
from contextlib import asynccontextmanager
from datetime import date, datetime, time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.database import COURTS, get_connection, init_db

OPENING_HOUR = 8
CLOSING_HOUR = 22


class BookingRequest(BaseModel):
    court_id: int
    date: date
    hour: int
    member_name: str = Field(min_length=1)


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

    connection = get_connection()
    try:
        cursor = connection.execute(
            "INSERT INTO bookings (court_id, date, hour, member_name) VALUES (?, ?, ?, ?)",
            (booking.court_id, booking.date.isoformat(), booking.hour, booking.member_name),
        )
        connection.commit()
        booking_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "This court is already booked for that hour")
    finally:
        connection.close()

    return {"id": booking_id, **booking.model_dump(mode="json")}


@app.get("/bookings")
def list_bookings(date: date):
    connection = get_connection()
    rows = connection.execute(
        "SELECT id, court_id, date, hour, member_name FROM bookings WHERE date = ? ORDER BY hour, court_id",
        (date.isoformat(),),
    ).fetchall()
    connection.close()
    return [dict(row) for row in rows]


@app.delete("/bookings/{booking_id}", status_code=204)
def cancel_booking(booking_id: int):
    connection = get_connection()
    cursor = connection.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    connection.commit()
    deleted = cursor.rowcount
    connection.close()
    if deleted == 0:
        raise HTTPException(404, f"Booking {booking_id} does not exist")