"""Acceptance tests for Sprint 2: US4 (select and hold seats) and US5 (create a booking).

Each test starts its own server with a fresh sample database, because bookings change state.
Sample data (see app.initialize_database): screening 1 is in Hall 1 (seat ids 1-12);
seat 2 has an active hold, seat 3 is sold (Issued), seat 4 has an expired hold.
Screening 3 is in Hall 2 (seat ids 13-24); screening 4 is in the past.
"""

import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import HOLD_MINUTES, create_server, timestamp


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class SprintTwoTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.sqlite3"
        self.server = create_server(port=0, db_path=self.db_path)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def get_json(self, path):
        with urlopen(self.base_url + path) as response:
            return json.load(response)

    def post_booking(self, **overrides):
        """POST /bookings; returns (status code, JSON body) for both success and error."""
        body = {"screeningId": 1, "seatIds": [5, 6], "fullName": "Ayşe Yılmaz",
                "email": "ayse@example.com"}
        body.update(overrides)
        request = Request(self.base_url + "/bookings", data=json.dumps(body).encode("utf-8"),
                          headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(request) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            with error:
                return error.code, json.load(error)

    def seat_status(self, screening_id, seat_id):
        seats = self.get_json(f"/screenings/{screening_id}/seats")["seats"]
        return next(seat["status"] for seat in seats if seat["seatId"] == seat_id)


class US4SelectAndHoldSeatsTests(SprintTwoTestCase):
    def test_selected_free_seats_become_held_for_ten_minutes(self):
        status, booking = self.post_booking(seatIds=[5, 6])
        self.assertEqual(status, 201)
        self.assertEqual([ticket["status"] for ticket in booking["tickets"]], ["Held", "Held"])
        hold = parse_time(booking["expiresAt"]) - parse_time(booking["createdAt"])
        self.assertEqual(hold, timedelta(minutes=HOLD_MINUTES))
        self.assertEqual(self.seat_status(1, 5), "held")
        self.assertEqual(self.seat_status(1, 6), "held")

    def test_seat_held_by_another_customer_cannot_be_selected(self):
        status, _ = self.post_booking(seatIds=[5], email="first@example.com")
        self.assertEqual(status, 201)
        status, body = self.post_booking(seatIds=[5, 7], email="second@example.com")
        self.assertEqual(status, 409)
        self.assertIn("held or sold", body["error"])
        self.assertEqual(self.seat_status(1, 7), "free")  # Nothing is held when one seat fails.

    def test_sold_and_sample_held_seats_are_rejected(self):
        for seat_id in (2, 3):  # 2 = active sample hold, 3 = issued ticket
            with self.subTest(seat_id=seat_id):
                status, _ = self.post_booking(seatIds=[seat_id])
                self.assertEqual(status, 409)

    def test_seat_with_expired_hold_can_be_held_again(self):
        self.assertEqual(self.seat_status(1, 4), "free")
        status, booking = self.post_booking(seatIds=[4])
        self.assertEqual(status, 201)
        self.assertEqual(booking["tickets"][0]["seatId"], 4)
        self.assertEqual(self.seat_status(1, 4), "held")

    def test_hold_stops_blocking_the_seat_after_it_expires(self):
        status, booking = self.post_booking(seatIds=[8])
        self.assertEqual(status, 201)
        past = timestamp(datetime.now(timezone.utc) - timedelta(minutes=1))
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("UPDATE booking SET expires_at = ? WHERE id = ?",
                               (past, booking["bookingId"]))
        self.assertEqual(self.seat_status(1, 8), "free")

    def test_two_customers_racing_for_one_seat_only_one_wins(self):
        def attempt(index):
            return self.post_booking(seatIds=[9], email=f"racer{index}@example.com")[0]

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(attempt, range(8)))
        self.assertEqual(results.count(201), 1)
        self.assertEqual(results.count(409), 7)


class US5CreateBookingTests(SprintTwoTestCase):
    def test_booking_is_pending_for_one_screening_with_price_and_customer(self):
        status, booking = self.post_booking(seatIds=[5, 6])
        self.assertEqual(status, 201)
        self.assertEqual(booking["status"], "Pending")
        self.assertEqual(booking["screening"]["screeningId"], 1)
        self.assertEqual(booking["screening"]["auditorium"], "Hall 1")
        self.assertEqual(len(booking["tickets"]), 2)
        self.assertEqual(booking["totalPrice"], 360.0)
        self.assertEqual(booking["customer"]["email"], "ayse@example.com")

    def test_booking_can_be_read_back(self):
        _, created = self.post_booking()
        stored = self.get_json(f"/bookings/{created['bookingId']}")
        self.assertEqual(stored, created)

    def test_booking_needs_at_least_one_seat(self):  # BR1
        status, body = self.post_booking(seatIds=[])
        self.assertEqual(status, 422)
        self.assertIn("at least one seat", body["error"])

    def test_seat_from_another_hall_is_rejected(self):  # BR3
        status, body = self.post_booking(screeningId=1, seatIds=[5, 13])
        self.assertEqual(status, 422)
        self.assertIn("not in this screening's hall", body["error"])
        self.assertEqual(self.seat_status(1, 5), "free")

    def test_invalid_requests_are_rejected_without_holding_seats(self):
        cases = [
            ({"seatIds": [5, 5]}, 422),
            ({"seatIds": [1, 4, 5, 6, 7, 8, 9]}, 422),
            ({"fullName": "  "}, 422),
            ({"email": "not-an-email"}, 422),
            ({"screeningId": 4}, 422),     # screening in the past
            ({"screeningId": 999}, 404),
            ({"screeningId": "1"}, 400),
        ]
        for overrides, expected in cases:
            with self.subTest(overrides=overrides):
                self.assertEqual(self.post_booking(**overrides)[0], expected)
        self.assertEqual(self.seat_status(1, 5), "free")

    def test_returning_customer_is_matched_by_email(self):
        _, first = self.post_booking(seatIds=[5], email="Ayse@Example.com")
        _, second = self.post_booking(seatIds=[6], email="ayse@example.com")
        with sqlite3.connect(self.db_path) as connection:
            customers = connection.execute(
                "SELECT COUNT(*) FROM customer WHERE email = 'ayse@example.com'").fetchone()[0]
        self.assertEqual(customers, 1)
        self.assertEqual(first["customer"], second["customer"])

    def test_unknown_booking_returns_404(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/bookings/999")
        self.assertEqual(error.exception.code, 404)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
