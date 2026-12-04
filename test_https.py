"""Check explicit HTTPS origins without making public network requests."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from database import init_database
from server import make_handler


class HttpsTests(unittest.TestCase):
    def start_server(self, public_origin):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        db = Path(folder.name) / "test.sqlite3"
        init_database(db)
        with patch.dict(os.environ, {"STREETLIGHT_PUBLIC_ORIGIN": public_origin}):
            handler = make_handler(db)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def request(self, server, origin, host=None):
        client = HTTPConnection("127.0.0.1", server.server_port)
        self.addCleanup(client.close)
        headers = {"Content-Type": "application/json"}
        if origin is not None:
            headers["Origin"] = origin
        if host:
            headers["Host"] = host
        client.request("POST", "/api/profile", json.dumps({"nickname":"Phone test","avatar":"star"}), headers)
        response = client.getresponse()
        result = response.status, response.getheader("Set-Cookie")
        response.read()
        return result

    def test_explicit_https_origin_and_secure_cookie(self):
        origin = "https://example-test.trycloudflare.com"
        server = self.start_server(origin)
        status, cookie = self.request(server, origin, "example-test.trycloudflare.com")
        self.assertEqual(status, 200)
        self.assertIn("; Secure", cookie)
        for wrong in ("https://evil.example", origin+".evil.example", "null", None):
            self.assertEqual(self.request(server, wrong)[0], 403)

    def test_local_app_still_works(self):
        server = self.start_server("https://example-test.trycloudflare.com")
        status, cookie = self.request(server, f"http://127.0.0.1:{server.server_port}")
        self.assertEqual(status, 200)
        self.assertNotIn("; Secure", cookie)

    def test_no_public_origin_by_default_or_forged_host(self):
        server = self.start_server("")
        self.assertEqual(self.request(server, "https://example-test.trycloudflare.com")[0], 403)
        self.assertEqual(self.request(server, "http://evil.example", "evil.example")[0], 403)

    def test_invalid_public_origin_rejected(self):
        for origin in ("http://example.com", "https://example.com/path", "https://user:password@example.com"):
            with patch.dict(os.environ, {"STREETLIGHT_PUBLIC_ORIGIN": origin}):
                with self.assertRaises(ValueError):
                    make_handler(Path("unused.sqlite3"))
