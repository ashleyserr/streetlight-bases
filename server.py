"""Browser routes: pages, private photos, profile creation and report saving."""
import json
import os
import re
import sqlite3
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from database import create_profile, get_profile, get_report, list_reports, save_report
from geocoding import lookup_address, GeocodingError
from rewards import AVATARS
from artwork import AVATAR_NAMES
from views import escape, home_values, render, report_cards, address_fields

STATIC_FOLDER = Path(__file__).resolve().parent / "static"
MAX_BODY_BYTES = 15 * 1024 * 1024
STATIC_FILES = {"style.css": "text/css", "app.js": "text/javascript", "map-config.js": "text/javascript",
    "vendor/leaflet/leaflet.css": "text/css", "vendor/leaflet/leaflet.js": "text/javascript",
    "vendor/leaflet/images/marker-icon.png": "image/png",
    "vendor/leaflet/images/marker-icon-2x.png": "image/png",
    "vendor/leaflet/images/marker-shadow.png": "image/png",
    "condition-guide/excellent.jpg": "image/jpeg",
    "condition-guide/fair.jpg": "image/jpeg",
    "condition-guide/bad.jpg": "image/jpeg"}


def make_handler(db_path):
    public_origin = os.environ.get("STREETLIGHT_PUBLIC_ORIGIN", "").strip()
    if public_origin:
        parsed = urlsplit(public_origin)
        if (parsed.scheme != "https" or not parsed.netloc or parsed.path
                or parsed.query or parsed.fragment or parsed.username or parsed.password):
            raise ValueError("STREETLIGHT_PUBLIC_ORIGIN must be one HTTPS origin without a path.")
    class Handler(BaseHTTPRequestHandler):
        def respond(self, content, status=200, content_type="text/html; charset=utf-8", cookie=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("X-Frame-Options", "DENY")
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(content)

        def json_response(self, values, status=200, cookie=None):
            self.respond(json.dumps(values).encode(), status, "application/json", cookie)

        def redirect(self, destination):
            self.send_response(303)
            self.send_header("Location", destination)
            self.end_headers()

        def profile(self):
            cookies = SimpleCookie()
            try:
                cookies.load(self.headers.get("Cookie", ""))
                profile_id = cookies["streetlight_profile"].value if "streetlight_profile" in cookies else ""
            except Exception:
                profile_id = ""
            return get_profile(db_path, profile_id)

        def do_GET(self):
            path = urlsplit(self.path).path
            name = path.removeprefix("/static/")
            if path.startswith("/static/") and name in STATIC_FILES:
                self.respond((STATIC_FOLDER / name).read_bytes(), content_type=STATIC_FILES[name])
                return
            profile = self.profile()
            if path == "/welcome":
                if profile:
                    self.redirect("/")
                    return
                choices = "".join(f'<label class="avatar-choice"><input type="radio" name="avatar" '
                                  f'value="{key}" {"checked" if key == "sun" else ""}>'
                                  f'<span>{icon}</span><small>{AVATAR_NAMES[key]}</small></label>'
                                  for key, icon in AVATARS.items())
                self.respond(render("welcome.html", avatar_choices=choices))
                return
            if not profile:
                self.redirect("/welcome")
                return
            reports = list_reports(db_path, profile["id"])
            if path == "/":
                values = home_values(profile, reports)
                self.respond(render("home.html", report_cards=report_cards(reports[:3]), **values))
            elif path == "/report":
                self.respond(render("report.html", request_id=uuid4(), nickname=escape(profile["nickname"])))
            elif path == "/history":
                self.respond(render("history.html", report_count=len(reports), report_cards=report_cards(reports)))
            elif re.fullmatch(r"/report/\d+", path):
                report = get_report(db_path, profile["id"], int(path.rsplit("/", 1)[1]))
                if not report:
                    self.send_error(404)
                    return
                number = report["id"]
                close = f'<img class="saved-photo" src="/photo/{number}/close" alt="Damage close-up">' if report["close_photo"] else ""
                self.respond(render("detail.html", report_id=number, condition=escape(report["condition"]),
                    notes=escape(report["notes"] or "No notes added."), created_at=escape(report["created_at"]),
                    latitude=report["latitude"], longitude=report["longitude"], accuracy=round(report["accuracy"]),
                    close_photo=close, captured_at=round(report["captured_at"]),
                    nearby_address=escape(report["nearby_address"] or "No address lookup saved. Coordinates are saved below."),
                    address_fields=address_fields(report["address_details"]), address_source=escape(report["address_source"] or "No address available")))
            elif re.fullmatch(r"/photo/\d+/(main|close)", path):
                _, _, number, kind = path.split("/")
                report = get_report(db_path, profile["id"], int(number))
                photo = report[f"{kind}_photo"] if report else None
                if photo:
                    self.respond(photo, content_type="image/jpeg")
                else:
                    self.send_error(404)
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path not in ("/api/profile", "/api/report", "/api/address"):
                self.json_response({"error": "Page not found."}, 404)
                return
            # Browser posts must come from this app, not another website.
            origin = self.headers.get("Origin")
            local_origins = {f"http://127.0.0.1:{self.server.server_port}",
                             f"http://localhost:{self.server.server_port}"}
            allowed_origins = local_origins | ({public_origin} if public_origin else set())
            if origin not in allowed_origins:
                self.json_response({"error": "Open this app directly and try again."}, 403)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > MAX_BODY_BYTES:
                    raise ValueError("The upload is too large. Each photo must be 5 MB or less.")
                if self.headers.get_content_type() != "application/json":
                    raise ValueError("Submit using the app's form.")
                values = json.loads(self.rfile.read(length))
                if not isinstance(values, dict):
                    raise ValueError("Invalid form.")
                if self.path == "/api/profile":
                    profile_id = create_profile(db_path, values)
                    cookie = f"streetlight_profile={profile_id}; Path=/; HttpOnly; SameSite=Lax; Max-Age=31536000"
                    if public_origin and origin == public_origin:
                        cookie += "; Secure"
                    self.json_response({"next": "/"}, cookie=cookie)
                    return
                profile = self.profile()
                if not profile:
                    self.json_response({"error": "Choose your nickname first.", "next": "/welcome"}, 401)
                    return
                if self.path == "/api/address":
                    self.json_response(lookup_address(db_path, values))
                    return
                number, created = save_report(db_path, profile["id"], values)
                self.json_response({"next": f"/report/{number}", "created": created})
            except GeocodingError as error:
                self.json_response({"error": str(error)}, error.status)
            except (ValueError, UnicodeError) as error:
                self.json_response({"error": str(error)}, 400)
            except sqlite3.IntegrityError:
                self.json_response({"error": "This report was already saved. Check My Reports."}, 409)
            except sqlite3.Error:
                self.json_response({"error": "Saving failed. Your report has not earned points. Please try again."}, 500)
    return Handler
