"""Integration checks for the Sprint 1 customer browsing flow."""

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from app import create_server


class SprintOneApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.server = create_server(port=0, db_path=Path(cls.temp_dir.name) / "test.sqlite3")
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        cls.temp_dir.cleanup()

    def get_json(self, path):
        with urlopen(self.base_url + path) as response:
            self.assertEqual(response.headers.get_content_type(), "application/json")
            return json.load(response)

    def test_us1_only_movies_with_future_screenings_are_listed(self):
        movies = self.get_json("/movies")["movies"]
        self.assertEqual({movie["movieId"] for movie in movies}, {1, 2})
        for movie in movies:
            self.assertTrue(movie["title"])
            self.assertGreater(movie["durationMinutes"], 0)
            self.assertTrue(movie["ageRating"])

    def test_us2_screenings_are_future_only_and_show_location_and_price(self):
        screenings = self.get_json("/movies/1/screenings")["screenings"]
        self.assertEqual([item["screeningId"] for item in screenings], [1, 2])
        self.assertEqual(screenings[0]["cinema"], "Aydın City Cinema")
        self.assertEqual(screenings[0]["auditorium"], "Hall 1")
        self.assertEqual(screenings[0]["baseTicketPrice"], 180.0)
        self.assertTrue(screenings[0]["startDateTime"].endswith("Z"))

    def test_us3_seats_are_from_selected_hall_with_three_availability_states(self):
        seat_map = self.get_json("/screenings/1/seats")
        self.assertEqual(seat_map["auditorium"], "Hall 1")
        self.assertTrue(seat_map["readOnly"])
        self.assertEqual(len(seat_map["seats"]), 12)
        seats = {(seat["row"], seat["number"]): seat["status"] for seat in seat_map["seats"]}
        self.assertEqual(seats[("A", 1)], "free")
        self.assertEqual(seats[("A", 2)], "held")
        self.assertEqual(seats[("A", 3)], "taken")
        self.assertEqual(seats[("A", 4)], "free")  # Expired hold is not active.
        other_hall = self.get_json("/screenings/3/seats")
        self.assertEqual(other_hall["auditorium"], "Hall 2")
        self.assertTrue(all(seat["status"] == "free" for seat in other_hall["seats"]))

    def test_unknown_movie_and_screening_return_404(self):
        for path in ("/movies/999/screenings", "/screenings/999/seats"):
            with self.subTest(path=path), self.assertRaises(HTTPError) as error:
                urlopen(self.base_url + path)
            self.assertEqual(error.exception.code, 404)
            error.exception.close()

    def test_web_page_is_served(self):
        with urlopen(self.base_url + "/") as response:
            html = response.read().decode("utf-8")
        self.assertIn("Find your next screening.", html)
        self.assertIn("/static/app.js", html)


if __name__ == "__main__":
    unittest.main()
