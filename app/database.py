import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.environ.get("BOOKINGS_DB", "bookings.db")
COURTS = [1, 2, 3]


@contextmanager
def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        with connection: 
            yield connection
    finally:
        connection.close()


def init_db():
    with connect() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                court_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                hour INTEGER NOT NULL,
                member_name TEXT NOT NULL,
                UNIQUE (court_id, date, hour)
            )
        """)
