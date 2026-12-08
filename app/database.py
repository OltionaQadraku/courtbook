import os
import sqlite3

DB_PATH = os.environ.get("BOOKINGS_DB", "bookings.db")
COURTS = [1, 2, 3]


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_connection()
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
    connection.commit()
    connection.close()