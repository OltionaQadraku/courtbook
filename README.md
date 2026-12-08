Courtbook

This is a small API for booking the 3 courts of a sports club. You book a court for one hour, you can cancel it, and you can see all bookings for a day. There is no frontend, you just send HTTP requests.

I made it with Python, FastAPI and SQLite.

How to run it

You need Python 3.11 or newer and git.

Clone the repo
bash
git clone https://github.com/OltionaQadraku/courtbook.git
cd courtbook
Make a virtual environment and activate it

On Windows (PowerShell):

powershell
python -m venv .venv
.venv\Scripts\activate

On macOS or Linux:

bash
python3 -m venv .venv
source .venv/bin/activate
Install the packages
bash
pip install -r requirements.txt
Start the server
bash
uvicorn app.main:app --port 8000

Now it runs on http://localhost:8000. The first time it starts it creates a bookings.db file, that's where the bookings are saved. If you want to see the endpoints in the browser you can open http://localhost:8000/docs.

Run the tests

You don't need the server running for this, the tests make their own database.

bash
pytest
Rules
The club has 3 courts, with id 1, 2 and 3.
It's open from 8:00 to 22:00. So you can book hours 8 to 21 (21 means 21:00 - 22:00).
One court can only be booked once for the same date and hour.
You can't book a time that already passed. This also counts for an hour that already started today.
Endpoints

If you are on Windows PowerShell write curl.exe instead of curl. The dates in the examples need to be in the future, so change them if they already passed.

Book a court
bash
curl -X POST http://localhost:8000/bookings \
  -H "Content-Type: application/json" \
  -d '{"court_id": 1, "date": "2027-01-15", "hour": 10, "member_name": "Ana"}'

You get back 201 and the booking:

json
{"id": 1, "court_id": 1, "date": "2027-01-15", "hour": 10, "member_name": "Ana"}
See the bookings of a day
bash
curl "http://localhost:8000/bookings?date=2027-01-15"

You get back 200 and a list. It's sorted by hour, and then by court.

Cancel a booking
bash
curl -X DELETE http://localhost:8000/bookings/1

You get back 204 and that hour is free again.

When something is wrong
What happened	Status	Message
Court is already booked for that hour	409	This court is already booked for that hour
Court doesn't exist	404	Court 4 does not exist
Hour is outside opening times	400	Courts can be booked from 8:00 to 22:00
Time is in the past	400	Cannot book a time in the past
Booking you want to cancel doesn't exist	404	Booking 1 does not exist
A field is missing or wrong, or the name is empty	422	The default FastAPI error, it says which field is wrong
How I made sure there are no double bookings

In the database there is a UNIQUE (court_id, date, hour) on the bookings table.

My first idea was to check if the hour is free and then save the booking. But if two requests come at the same time, both can see the hour as free and both get saved. So I don't check first. I just try to insert. SQLite only lets one write happen at a time, so if two requests come together only one insert works. The other one fails with IntegrityError because of the UNIQUE, and then the API returns 409.

There is a test for this, test_simultaneous_requests_give_only_one_booking. It sends 10 requests for the same court and hour at the same time and checks that only one gets 201.

Decisions
FastAPI because it checks the types and the date format by itself and gives errors back, so I didn't have to write that.
SQLite because it's just one file, you don't install anything, and the bookings stay after a restart.
Courts and opening hours are constants in the code and not in a table. For now they don't change, so a table felt like too much.
Status codes. 404 when something doesn't exist, 400 when the request breaks a rule, 409 when the hour is taken.
"In the past" uses the server time. For one club in one city that's ok.
What I left out
Login. Right now anyone can book or cancel any booking.
A limit per member, like max 2 hours a day.
Booking more than one hour in one request.
Holidays or different hours on some days.
What I would do next
Add members and login, so you can only cancel your own bookings.
Put courts and opening hours in the database, so the club can change them without changing code.
Use real time zones and not the server time.
Add a Dockerfile so it starts with one command.
What I added
Empty names are not allowed. A booking without a name, or with only spaces, doesn't help the club.
BOOKINGS_DB setting. You can choose which database file to use. I use this so the tests run on their own temporary database and never touch the real bookings.
Use of AI

I used Claude (chat) to understand the task and plan it step by step. It wrote the first versions of the code, the tests and this README. I went through every step myself, ran it, tried it in /docs and only committed when it worked. Later I used Claude Code to check the project against the task, fix a typo in pytest.ini, pin the package versions and add the check for blank names. I can explain every part of the code.