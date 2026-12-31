"""Movie theater ticket system: Sprint 1 browsing + Sprint 2 seat holds and bookings."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "data" / "theater.sqlite3"
HOLD_MINUTES = 10
MAX_SEATS_PER_BOOKING = 6
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
BOOKING_LOCK = threading.Lock()


class BookingError(Exception):
    """A booking request that breaks a business rule; carries the HTTP status to return."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS movie (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    age_rating TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cinema (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    address TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS auditorium (
    id INTEGER PRIMARY KEY,
    cinema_id INTEGER NOT NULL REFERENCES cinema(id),
    hall_name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS seat (
    id INTEGER PRIMARY KEY,
    auditorium_id INTEGER NOT NULL REFERENCES auditorium(id),
    row_label TEXT NOT NULL,
    seat_number INTEGER NOT NULL,
    UNIQUE (auditorium_id, row_label, seat_number)
);
CREATE TABLE IF NOT EXISTS screening (
    id INTEGER PRIMARY KEY,
    movie_id INTEGER NOT NULL REFERENCES movie(id),
    auditorium_id INTEGER NOT NULL REFERENCES auditorium(id),
    start_datetime TEXT NOT NULL,
    base_ticket_price REAL NOT NULL CHECK (base_ticket_price >= 0)
);
CREATE TABLE IF NOT EXISTS customer (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS booking (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customer(id),
    screening_id INTEGER NOT NULL REFERENCES screening(id),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Pending', 'Confirmed', 'Expired'))
);
CREATE TABLE IF NOT EXISTS ticket (
    id INTEGER PRIMARY KEY,
    booking_id INTEGER NOT NULL REFERENCES booking(id),
    seat_id INTEGER NOT NULL REFERENCES seat(id),
    price REAL NOT NULL CHECK (price >= 0),
    status TEXT NOT NULL CHECK (status IN ('Held', 'Issued', 'Released'))
);
"""


def timestamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def connect(db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: Path, now: datetime | None = None) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    now = now or datetime.now(timezone.utc)
    with closing(connect(db_path)) as connection, connection:
        connection.executescript(SCHEMA)
        if connection.execute("SELECT 1 FROM movie LIMIT 1").fetchone():
            return

        connection.executemany(
            "INSERT INTO movie (id, title, duration_minutes, age_rating) VALUES (?, ?, ?, ?)",
            [
                (1, "The Last Orbit", 124, "13+"),
                (2, "Midnight in the Museum", 108, "7+"),
                (3, "Yesterday's Premiere", 96, "General"),
            ],
        )
        connection.execute(
            "INSERT INTO cinema (id, name, address) VALUES (1, ?, ?)",
            ("Aydın City Cinema", "Aydın City Center"),
        )
        connection.execute(
            "INSERT INTO auditorium (id, cinema_id, hall_name) VALUES (1, 1, 'Hall 1')"
        )
        connection.execute(
            "INSERT INTO auditorium (id, cinema_id, hall_name) VALUES (2, 1, 'Hall 2')"
        )
        seats = []
        for auditorium_id in (1, 2):
            for row_index, row_label in enumerate(("A", "B")):
                for seat_number in range(1, 7):
                    seat_id = (auditorium_id - 1) * 12 + row_index * 6 + seat_number
                    seats.append((seat_id, auditorium_id, row_label, seat_number))
        connection.executemany(
            "INSERT INTO seat (id, auditorium_id, row_label, seat_number) VALUES (?, ?, ?, ?)",
            seats,
        )
        connection.executemany(
            "INSERT INTO screening (id, movie_id, auditorium_id, start_datetime, base_ticket_price) VALUES (?, ?, ?, ?, ?)",
            [
                (1, 1, 1, timestamp(now + timedelta(days=30)), 180.0),
                (2, 1, 1, timestamp(now + timedelta(days=32)), 180.0),
                (3, 2, 2, timestamp(now + timedelta(days=31)), 150.0),
                (4, 1, 1, timestamp(now - timedelta(days=2)), 160.0),
                (5, 3, 2, timestamp(now - timedelta(days=1)), 120.0),
            ],
        )
        connection.execute(
            "INSERT INTO customer (id, full_name, email) VALUES (1, 'Sample Customer', 'sample@example.invalid')"
        )
        connection.executemany(
            "INSERT INTO booking (id, customer_id, screening_id, created_at, expires_at, status) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, 1, 1, timestamp(now - timedelta(minutes=1)), timestamp(now + timedelta(hours=1)), "Pending"),
                (2, 1, 1, timestamp(now - timedelta(hours=2)), timestamp(now - timedelta(hours=1)), "Confirmed"),
                (3, 1, 1, timestamp(now - timedelta(hours=2)), timestamp(now - timedelta(hours=1)), "Expired"),
            ],
        )
        connection.executemany(
            "INSERT INTO ticket (id, booking_id, seat_id, price, status) VALUES (?, ?, ?, ?, ?)",
            [(1, 1, 2, 180.0, "Held"), (2, 2, 3, 180.0, "Issued"), (3, 3, 4, 180.0, "Held")],
        )


def list_movies(connection: sqlite3.Connection, now: str) -> list[dict]:
    rows = connection.execute(
        """SELECT m.id, m.title, m.duration_minutes, m.age_rating
           FROM movie AS m
           WHERE EXISTS (
               SELECT 1 FROM screening AS s
               WHERE s.movie_id = m.id AND s.start_datetime > ?
           )
           ORDER BY m.title""",
        (now,),
    ).fetchall()
    return [
        {"movieId": row["id"], "title": row["title"],
         "durationMinutes": row["duration_minutes"], "ageRating": row["age_rating"]}
        for row in rows
    ]


def list_screenings(connection: sqlite3.Connection, movie_id: int, now: str) -> list[dict] | None:
    if not connection.execute("SELECT 1 FROM movie WHERE id = ?", (movie_id,)).fetchone():
        return None
    rows = connection.execute(
        """SELECT s.id, s.start_datetime, s.base_ticket_price,
                  c.name AS cinema_name, a.hall_name
           FROM screening AS s
           JOIN auditorium AS a ON a.id = s.auditorium_id
           JOIN cinema AS c ON c.id = a.cinema_id
           WHERE s.movie_id = ? AND s.start_datetime > ?
           ORDER BY s.start_datetime""",
        (movie_id, now),
    ).fetchall()
    return [
        {"screeningId": row["id"], "startDateTime": row["start_datetime"],
         "cinema": row["cinema_name"], "auditorium": row["hall_name"],
         "baseTicketPrice": row["base_ticket_price"]}
        for row in rows
    ]


def active_seat_statuses(connection: sqlite3.Connection, screening_id: int, now: str) -> dict[int, str]:
    """Seats with an active ticket for one screening: 'taken' (Issued) or 'held' (unexpired Held).

    Business rule 2: a seat can have at most one active (Held or Issued) ticket per screening.
    An expired hold no longer blocks the seat, even before US7 marks the booking Expired.
    """
    ticket_rows = connection.execute(
        """SELECT t.seat_id, t.status AS ticket_status, b.status AS booking_status, b.expires_at
           FROM ticket AS t JOIN booking AS b ON b.id = t.booking_id
           WHERE b.screening_id = ?""",
        (screening_id,),
    ).fetchall()
    status_by_seat: dict[int, str] = {}
    for row in ticket_rows:
        if row["ticket_status"] == "Issued" and row["booking_status"] == "Confirmed":
            status_by_seat[row["seat_id"]] = "taken"
        elif (row["ticket_status"] == "Held" and row["booking_status"] == "Pending"
              and row["expires_at"] > now and status_by_seat.get(row["seat_id"]) != "taken"):
            status_by_seat[row["seat_id"]] = "held"
    return status_by_seat


def list_seats(connection: sqlite3.Connection, screening_id: int, now: str) -> dict | None:
    screening = connection.execute(
        """SELECT s.auditorium_id, a.hall_name, c.name AS cinema_name
           FROM screening AS s
           JOIN auditorium AS a ON a.id = s.auditorium_id
           JOIN cinema AS c ON c.id = a.cinema_id
           WHERE s.id = ?""",
        (screening_id,),
    ).fetchone()
    if screening is None:
        return None
    seat_rows = connection.execute(
        "SELECT id, row_label, seat_number FROM seat WHERE auditorium_id = ? ORDER BY row_label, seat_number",
        (screening["auditorium_id"],),
    ).fetchall()
    status_by_seat = active_seat_statuses(connection, screening_id, now)
    return {
        "screeningId": screening_id,
        "cinema": screening["cinema_name"],
        "auditorium": screening["hall_name"],
        "holdMinutes": HOLD_MINUTES,
        "seats": [
            {"seatId": row["id"], "row": row["row_label"], "number": row["seat_number"],
             "status": status_by_seat.get(row["id"], "free")}
            for row in seat_rows
        ],
    }


def get_booking(connection: sqlite3.Connection, booking_id: int) -> dict | None:
    booking = connection.execute(
        """SELECT b.id, b.created_at, b.expires_at, b.status, b.screening_id,
                  c.full_name, c.email, s.start_datetime, m.title,
                  a.hall_name, ci.name AS cinema_name
           FROM booking AS b
           JOIN customer AS c ON c.id = b.customer_id
           JOIN screening AS s ON s.id = b.screening_id
           JOIN movie AS m ON m.id = s.movie_id
           JOIN auditorium AS a ON a.id = s.auditorium_id
           JOIN cinema AS ci ON ci.id = a.cinema_id
           WHERE b.id = ?""",
        (booking_id,),
    ).fetchone()
    if booking is None:
        return None
    tickets = connection.execute(
        """SELECT t.id, t.price, t.status, se.id AS seat_id, se.row_label, se.seat_number
           FROM ticket AS t JOIN seat AS se ON se.id = t.seat_id
           WHERE t.booking_id = ?
           ORDER BY se.row_label, se.seat_number""",
        (booking_id,),
    ).fetchall()
    return {
        "bookingId": booking["id"],
        "status": booking["status"],
        "createdAt": booking["created_at"],
        "expiresAt": booking["expires_at"],
        "customer": {"fullName": booking["full_name"], "email": booking["email"]},
        "screening": {
            "screeningId": booking["screening_id"], "movie": booking["title"],
            "startDateTime": booking["start_datetime"],
            "cinema": booking["cinema_name"], "auditorium": booking["hall_name"],
        },
        "tickets": [
            {"ticketId": row["id"], "seatId": row["seat_id"], "row": row["row_label"],
             "number": row["seat_number"], "price": row["price"], "status": row["status"]}
            for row in tickets
        ],
        "totalPrice": round(sum(row["price"] for row in tickets), 2),
    }


def validate_booking_request(payload: object) -> tuple[int, list[int], str, str]:
    """Check the request shape before touching the database (US5 input rules)."""
    if not isinstance(payload, dict):
        raise BookingError(400, "Request body must be a JSON object.")
    screening_id = payload.get("screeningId")
    seat_ids = payload.get("seatIds")
    full_name = str(payload.get("fullName", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    if not isinstance(screening_id, int) or isinstance(screening_id, bool):
        raise BookingError(400, "screeningId must be a number.")
    if not isinstance(seat_ids, list) or not seat_ids:
        raise BookingError(422, "Select at least one seat.")
    if not all(isinstance(seat, int) and not isinstance(seat, bool) for seat in seat_ids):
        raise BookingError(400, "seatIds must be a list of numbers.")
    if len(set(seat_ids)) != len(seat_ids):
        raise BookingError(422, "The same seat was selected twice.")
    if len(seat_ids) > MAX_SEATS_PER_BOOKING:
        raise BookingError(422, f"A booking can hold at most {MAX_SEATS_PER_BOOKING} seats.")
    if not full_name:
        raise BookingError(422, "Enter your full name.")
    if not EMAIL_PATTERN.fullmatch(email):
        raise BookingError(422, "Enter a valid e-mail address.")
    return screening_id, seat_ids, full_name, email


def create_booking(connection: sqlite3.Connection, payload: object, now: datetime) -> dict:
    """US4 + US5: hold the selected seats for HOLD_MINUTES inside one new Pending booking.

    Business rules checked here:
      BR1 - a booking has at least one ticket and all of them are for its one screening;
      BR2 - a seat can have at most one active (Held or Issued) ticket per screening;
      BR3 - every seat must belong to the auditorium that hosts the screening.
    Raises BookingError for rule violations; the caller holds BOOKING_LOCK and the
    write transaction so two customers cannot hold the same seat at the same time.
    """
    screening_id, seat_ids, full_name, email = validate_booking_request(payload)
    now_text = timestamp(now)
    screening = connection.execute(
        "SELECT id, auditorium_id, start_datetime, base_ticket_price FROM screening WHERE id = ?",
        (screening_id,),
    ).fetchone()
    if screening is None:
        raise BookingError(404, "Screening not found.")
    if screening["start_datetime"] <= now_text:
        raise BookingError(422, "This screening has already started.")

    placeholders = ",".join("?" for _ in seat_ids)
    hall_seats = {
        row["id"] for row in connection.execute(
            f"SELECT id FROM seat WHERE auditorium_id = ? AND id IN ({placeholders})",
            (screening["auditorium_id"], *seat_ids),
        )
    }
    if hall_seats != set(seat_ids):
        raise BookingError(422, "Some seats are not in this screening's hall.")

    active = active_seat_statuses(connection, screening_id, now_text)
    unavailable = sorted(seat for seat in seat_ids if seat in active)
    if unavailable:
        raise BookingError(409, "Some seats were just held or sold by someone else. Please choose again.")

    customer = connection.execute("SELECT id FROM customer WHERE email = ?", (email,)).fetchone()
    if customer is None:
        customer_id = connection.execute(
            "INSERT INTO customer (full_name, email) VALUES (?, ?)", (full_name, email)
        ).lastrowid
    else:
        customer_id = customer["id"]

    booking_id = connection.execute(
        """INSERT INTO booking (customer_id, screening_id, created_at, expires_at, status)
           VALUES (?, ?, ?, ?, 'Pending')""",
        (customer_id, screening_id, now_text, timestamp(now + timedelta(minutes=HOLD_MINUTES))),
    ).lastrowid
    connection.executemany(
        "INSERT INTO ticket (booking_id, seat_id, price, status) VALUES (?, ?, ?, 'Held')",
        [(booking_id, seat_id, screening["base_ticket_price"]) for seat_id in seat_ids],
    )
    return get_booking(connection, booking_id)


def create_server(host: str = "127.0.0.1", port: int = 8000,
                  db_path: Path = DEFAULT_DB) -> ThreadingHTTPServer:
    initialize_database(db_path)
    static_files = {
        "/": (ROOT / "static" / "index.html", "text/html; charset=utf-8"),
        "/static/app.js": (ROOT / "static" / "app.js", "text/javascript; charset=utf-8"),
        "/static/styles.css": (ROOT / "static" / "styles.css", "text/css; charset=utf-8"),
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path = urlsplit(self.path).path
            now = timestamp(datetime.now(timezone.utc))
            if path == "/movies":
                with closing(connect(db_path)) as connection, connection:
                    self.send_json({"movies": list_movies(connection, now)})
                return
            if match := re.fullmatch(r"/movies/(\d+)/screenings", path):
                with closing(connect(db_path)) as connection, connection:
                    screenings = list_screenings(connection, int(match.group(1)), now)
                if screenings is None:
                    self.send_json({"error": "Movie not found"}, 404)
                else:
                    self.send_json({"movieId": int(match.group(1)), "screenings": screenings})
                return
            if match := re.fullmatch(r"/screenings/(\d+)/seats", path):
                with closing(connect(db_path)) as connection, connection:
                    seat_map = list_seats(connection, int(match.group(1)), now)
                self.send_json(seat_map if seat_map is not None else {"error": "Screening not found"},
                               200 if seat_map is not None else 404)
                return
            if match := re.fullmatch(r"/bookings/(\d+)", path):
                with closing(connect(db_path)) as connection, connection:
                    booking = get_booking(connection, int(match.group(1)))
                self.send_json(booking if booking is not None else {"error": "Booking not found"},
                               200 if booking is not None else 404)
                return
            if path in static_files:
                file_path, content_type = static_files[path]
                body = file_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_json({"error": "Not found"}, 404)

        def do_POST(self) -> None:
            path = urlsplit(self.path).path
            if path != "/bookings":
                self.send_json({"error": "Not found"}, 404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length) or b"null")
            except (ValueError, json.JSONDecodeError):
                self.send_json({"error": "Request body must be valid JSON."}, 400)
                return
            try:
                with BOOKING_LOCK, closing(connect(db_path)) as connection:
                    connection.execute("BEGIN IMMEDIATE")
                    try:
                        booking = create_booking(connection, payload, datetime.now(timezone.utc))
                        connection.commit()
                    except Exception:
                        connection.rollback()
                        raise
            except BookingError as error:
                self.send_json({"error": error.message}, error.status)
                return
            self.send_json(booking, 201)

        def send_json(self, value: dict, status: int = 200) -> None:
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            print("%s - %s" % (self.address_string(), format % args))

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    database = Path(os.environ.get("THEATER_DB_PATH", DEFAULT_DB))
    server = create_server(port=int(os.environ.get("PORT", "8000")), db_path=database)
    print(f"Movie theater app (Sprint 2): http://127.0.0.1:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
