"""Check the app with python3 -m unittest -v."""
import base64
import io
import json
import tempfile
import threading
import time
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4
from PIL import Image
from database import create_profile, get_report, init_database, list_reports, save_report
from rewards import get_rewards
from server import make_handler
from validation import decode_photo, validate_location


def photo(color="blue"):
    output = io.BytesIO()
    Image.new("RGB", (32, 32), color).save(output, format="PNG")
    return "data:image/png;base64," + base64.b64encode(output.getvalue()).decode()


class AppTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db = Path(self.folder.name) / "app.sqlite3"
        init_database(self.db)
        self.profile = create_profile(self.db, {"nickname": "Tester", "avatar": "star"})

    def report(self, color="blue"):
        return dict(request_id=str(uuid4()), condition="Excellent", notes="Fictional test",
                    latitude=40.75, longitude=-73.98, accuracy=12,
                    captured_at=time.time() * 1000, location_confirmed=True, main_photo=photo(color), close_photo=None)

    def test_photos_location_and_points_save(self):
        values = self.report()
        values["close_photo"] = photo("red")
        number, created = save_report(self.db, self.profile, values)
        row = get_report(self.db, self.profile, number)
        self.assertTrue(created)
        self.assertTrue(row["main_photo"].startswith(b"\xff\xd8"))
        self.assertTrue(row["close_photo"].startswith(b"\xff\xd8"))
        self.assertEqual(row["latitude"], 40.75)
        self.assertEqual(get_rewards(len(list_reports(self.db, self.profile)))["points"], 10)

    def test_retry_saves_only_once(self):
        values = self.report()
        number, _ = save_report(self.db, self.profile, values)
        self.assertEqual(save_report(self.db, self.profile, values), (number, False))
        self.assertEqual(len(list_reports(self.db, self.profile)), 1)

    def test_duplicate_photo_gets_no_extra_reward(self):
        save_report(self.db, self.profile, self.report())
        with self.assertRaisesRegex(ValueError, "already submitted"):
            save_report(self.db, self.profile, self.report())
        self.assertEqual(len(list_reports(self.db, self.profile)), 1)

    def test_bad_close_up_cannot_save_partial_report(self):
        values = self.report()
        values["close_photo"] = "data:image/jpeg;base64,aW52YWxpZA=="
        with self.assertRaises(ValueError):
            save_report(self.db, self.profile, values)
        self.assertEqual(list_reports(self.db, self.profile), [])

    def test_main_photo_required(self):
        values = self.report()
        values["main_photo"] = None
        with self.assertRaises(ValueError):
            save_report(self.db, self.profile, values)

    def test_location_required_finite_and_recent(self):
        for field, value in [("latitude", None), ("latitude", True), ("latitude", 91), ("longitude", -181),
                             ("accuracy", 0), ("accuracy", float("nan")),
                             ("captured_at", (time.time() - 601) * 1000),
                             ("captured_at", (time.time() + 120) * 1000)]:
            values = self.report()
            values[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                validate_location(values)

    def test_location_must_be_confirmed(self):
        for value in (False, None, "true", 1):
            values = self.report()
            values["location_confirmed"] = value
            with self.assertRaisesRegex(ValueError, "Confirm your device location"):
                save_report(self.db, self.profile, values)

    def test_new_jersey_location_saves(self):
        values = self.report()
        values.update(latitude=40.7357, longitude=-74.1724, accuracy=15)
        number, _ = save_report(self.db, self.profile, values)
        row = get_report(self.db, self.profile, number)
        self.assertEqual((row["latitude"], row["longitude"], row["accuracy"]), (40.7357, -74.1724, 15))
        self.assertEqual(row["captured_at"], values["captured_at"])

    def test_nyc_boundary_check_is_deferred(self):
        values = self.report()
        values.update(latitude=51.5, longitude=-0.12)
        self.assertEqual(validate_location(values)[:2], (51.5, -0.12))

    def test_equal_points_for_all_conditions(self):
        for condition, color in zip(("Excellent", "Fair", "Bad condition"), ("red", "blue", "green")):
            values = self.report(color)
            values["condition"] = condition
            save_report(self.db, self.profile, values)
        self.assertEqual(get_rewards(3)["points"], 30)
        self.assertIn("Community Helper", get_rewards(3)["badges"])

    def test_badge_and_level_boundaries(self):
        self.assertEqual(get_rewards(0)["badges"], [])
        self.assertEqual(get_rewards(1)["badges"], ["First Report"])
        self.assertEqual(get_rewards(4)["level"], 1)
        self.assertEqual(get_rewards(5)["level"], 2)
        self.assertEqual(get_rewards(5)["level_progress"], 0)
        self.assertIn("Base Champion", get_rewards(5)["badges"])

    def test_added_badge_thresholds(self):
        for threshold, name in ((10, "Neighborhood Scout"), (20, "Streetlight Explorer"), (50, "Community Legend")):
            self.assertNotIn(name, get_rewards(threshold - 1)["badges"])
            self.assertIn(name, get_rewards(threshold)["badges"])

    def test_same_nickname_has_separate_guest_history(self):
        number, _ = save_report(self.db, self.profile, self.report())
        other = create_profile(self.db, {"nickname": "Tester", "avatar": "leaf"})
        self.assertIsNone(get_report(self.db, other, number))
        self.assertEqual(list_reports(self.db, other), [])

    def test_database_persists(self):
        save_report(self.db, self.profile, self.report())
        init_database(self.db)
        self.assertEqual(len(list_reports(self.db, self.profile)), 1)

    def test_invalid_profile_and_condition(self):
        with self.assertRaises(ValueError):
            create_profile(self.db, {"nickname": " ", "avatar": "sun"})
        with self.assertRaises(ValueError):
            create_profile(self.db, {"nickname": "Tester", "avatar": "unknown"})
        with self.assertRaises(ValueError):
            create_profile(self.db, {"nickname": "Tester", "avatar": []})
        values = self.report()
        values["condition"] = "unknown"
        with self.assertRaises(ValueError):
            save_report(self.db, self.profile, values)

    def test_fake_and_oversized_images_rejected(self):
        with self.assertRaises(ValueError):
            decode_photo("data:image/png;base64," + base64.b64encode(b"not an image").decode())
        with self.assertRaisesRegex(ValueError, "5 MB"):
            decode_photo("data:image/png;base64," + base64.b64encode(b"x" * (5 * 1024 * 1024 + 1)).decode())

    def test_browser_routes_origin_and_photo_privacy(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.db))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        client = HTTPConnection("127.0.0.1", server.server_port)
        self.addCleanup(client.close)
        headers = {"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{server.server_port}"}
        client.request("POST", "/api/profile", json.dumps({"nickname": "Browser Test", "avatar": "sun"}), headers)
        response = client.getresponse()
        self.assertEqual(response.status, 200)
        cookie = response.getheader("Set-Cookie").split(";", 1)[0]
        response.read()
        headers["Cookie"] = cookie
        client.request("POST", "/api/report", json.dumps(self.report()), headers)
        response = client.getresponse()
        self.assertEqual(response.status, 200)
        number = int(json.loads(response.read())["next"].rsplit("/", 1)[1])
        for path, expected in [("/", b"10"), ("/history", b"1 observation"),
                               (f"/report/{number}", b"is saved"),
                               (f"/photo/{number}/main", b"\xff\xd8"),
                               ("/static/app.js", b"getCurrentPosition"), ("/static/style.css", b"--lime")]:
            client.request("GET", path, headers={"Cookie": cookie})
            response = client.getresponse()
            self.assertEqual(response.status, 200, path)
            self.assertEqual(response.getheader("Referrer-Policy"), "strict-origin-when-cross-origin")
            self.assertIn(expected, response.read(), path)
        client.request("GET", f"/photo/{number}/main", headers={"Cookie": f"streetlight_profile={self.profile}"})
        response = client.getresponse()
        self.assertEqual(response.status, 404)
        response.read()
        headers["Origin"] = "https://another-site.example"
        client.request("POST", "/api/report", json.dumps(self.report("red")), headers)
        response = client.getresponse()
        self.assertEqual(response.status, 403)
        response.read()


if __name__ == "__main__":
    unittest.main()
