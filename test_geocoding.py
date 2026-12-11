"""Address tests use fake provider responses, not the public service."""
import io
import json
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import test_app as fixtures
from database import connect, get_report, init_database, save_report
from geocoding import GeocodingError, lookup_address, normalize
from views import address_fields
from address_helpers import format_address


SAMPLE = {"display_name": "Example Street, Newark, New Jersey, 07102, United States",
          "address": {"road": "Example Street", "city": "Newark", "state": "New Jersey", "postcode": "07102"}}


class AddressTests(unittest.TestCase):
    setUp = fixtures.AppTests.setUp
    report = fixtures.AppTests.report

    def fake_response(self, values=SAMPLE):
        return io.BytesIO(json.dumps(values).encode())

    def test_cache_rate_and_server_side_address_save(self):
        values = self.report()
        with patch("geocoding.urlopen", return_value=self.fake_response()) as request:
            first = lookup_address(self.db, values)
            again = lookup_address(self.db, values)
            self.assertEqual(request.call_count, 1)
            self.assertTrue(again["cached"])
            self.assertEqual(first["lookup_id"], again["lookup_id"])
            sent = request.call_args.args[0]
            self.assertIn("StreetlightBasesProject", sent.get_header("User-agent"))
            self.assertNotIn("nickname", sent.full_url)
            self.assertEqual(first["postcode"], "07102")
            other = {**values, "latitude": 40.7357}
            with self.assertRaises(GeocodingError) as error:
                lookup_address(self.db, other)
            self.assertEqual(error.exception.status, 429)
            self.assertEqual(request.call_count, 1)
        values.update(address_lookup_id=first["lookup_id"], nearby_address="FORGED ADDRESS")
        number, _ = save_report(self.db, self.profile, values)
        row = get_report(self.db, self.profile, number)
        self.assertEqual(row["nearby_address"], format_address(first))
        self.assertEqual(json.loads(row["address_details"])["city"], "Newark")
        self.assertEqual(row["address_source"], "OpenStreetMap / Nominatim")

    def test_address_cannot_be_attached_to_other_position(self):
        values = self.report()
        with patch("geocoding.urlopen", return_value=self.fake_response()):
            result = lookup_address(self.db, values)
        values.update(address_lookup_id=result["lookup_id"], longitude=-74.1)
        with self.assertRaisesRegex(ValueError, "does not match"):
            save_report(self.db, self.profile, values)

    def test_missing_fields_do_not_invent_address(self):
        result = normalize({"display_name": "Newark, New Jersey", "address": {"city": "Newark", "state": "New Jersey"}})
        self.assertEqual(result["street"], "")
        self.assertEqual(result["postcode"], "")
        with self.assertRaises(GeocodingError):
            normalize({"error": "No coverage"})
        self.assertIn("Not available", address_fields(json.dumps(result)))

    def test_timeout_does_not_prevent_coordinate_only_save(self):
        values = self.report()
        with patch("geocoding.urlopen", side_effect=URLError("offline")):
            with self.assertRaises(GeocodingError):
                lookup_address(self.db, values)
        number, _ = save_report(self.db, self.profile, values)
        self.assertEqual(get_report(self.db, self.profile, number)["nearby_address"], "")

    def test_retry_after_backoff_is_shared_and_persistent(self):
        values = self.report()
        failure = HTTPError("https://example.invalid", 429, "Busy", {"Retry-After": "60"}, None)
        with patch("geocoding.urlopen", side_effect=failure) as request:
            with self.assertRaises(GeocodingError):
                lookup_address(self.db, values)
            with self.assertRaises(GeocodingError) as error:
                lookup_address(self.db, {**values, "latitude": 41})
            self.assertEqual(error.exception.status, 429)
            self.assertEqual(request.call_count, 1)
        with connect(self.db) as db:
            self.assertGreater(db.execute("SELECT last_request FROM geocoding_state").fetchone()[0], time.time()+55)

    def test_database_upgrade_preserves_saved_reports(self):
        number, _ = save_report(self.db, self.profile, self.report())
        with connect(self.db) as db:
            for name in ("nearby_address", "address_details", "address_source"):
                db.execute(f"ALTER TABLE reports DROP COLUMN {name}")
        init_database(self.db)
        row = get_report(self.db, self.profile, number)
        self.assertTrue(row["main_photo"])
        self.assertEqual(row["nearby_address"], "")

    def test_result_text_is_escaped(self):
        result = address_fields(json.dumps({"street": '<script>alert(1)</script>'}))
        self.assertNotIn('<script>', result)
        self.assertIn('&lt;script&gt;', result)

    def test_disabled_provider_does_not_make_network_request(self):
        with patch("geocoding.settings", side_effect=GeocodingError("Disabled")), patch("geocoding.urlopen") as request:
            with self.assertRaises(GeocodingError):
                lookup_address(self.db, self.report())
            request.assert_not_called()

    def test_reporter_correction_keeps_device_coordinates_and_original_lookup(self):
        values = self.report()
        with patch("geocoding.urlopen", return_value=self.fake_response()):
            original = lookup_address(self.db, values)
        values.update(address_lookup_id=original["lookup_id"], address_correction={
            "street": "615 Example Street", "city": "Example Town", "state": "New Jersey", "postcode": "07007"})
        number, _ = save_report(self.db, self.profile, values)
        row = get_report(self.db, self.profile, number)
        self.assertEqual((row["latitude"], row["longitude"]), (values["latitude"], values["longitude"]))
        self.assertEqual(row["nearby_address"], "615 Example Street, Example Town, New Jersey 07007")
        details = json.loads(row["address_details"])
        self.assertTrue(details["edited"])
        self.assertEqual(details["original_lookup"]["city"], "Newark")
        self.assertIn("Reporter-corrected", row["address_source"])

    def test_manual_address_can_fill_failed_lookup_without_fake_verification(self):
        values = self.report()
        values["address_correction"] = {"street": "Example Road", "city": "London", "state": "", "postcode": "SW1A 1AA"}
        number, _ = save_report(self.db, self.profile, values)
        row = get_report(self.db, self.profile, number)
        self.assertEqual(row["nearby_address"], "Example Road, London, SW1A 1AA")
        self.assertIsNone(json.loads(row["address_details"])["original_lookup"])
        self.assertIn("Reporter-corrected", row["address_source"])

    def test_invalid_corrections_are_rejected(self):
        for correction in ("bad", {}, {"street": "x"*251}, {"street": ["bad"]}):
            values = self.report()
            values["address_correction"] = correction
            with self.assertRaises(ValueError):
                save_report(self.db, self.profile, values)


if __name__ == "__main__":
    unittest.main()
