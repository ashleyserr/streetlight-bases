"""User-triggered nearby address lookup, with a shared SQLite cache and rate gate."""
import json
import os
import ssl
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4
import certifi

from database import connect
from validation import validate_location

CACHE_LIFETIME = 7 * 24 * 60 * 60
REQUEST_INTERVAL = 1.1
MAX_RESPONSE_BYTES = 256 * 1024


class GeocodingError(Exception):
    def __init__(self, message, status=503):
        super().__init__(message)
        self.status = status


def settings():
    # Re-read configuration on each lookup so the operator can change/disable
    # the service without changing application code or shipping an update.
    path = Path(os.environ.get("STREETLIGHT_GEOCODING_CONFIG",
                               Path(__file__).with_name("geocoding-config.json")))
    try:
        values = json.loads(path.read_text())
        if not isinstance(values, dict) or values.get("enabled") is not True:
            raise GeocodingError("Address lookup is currently disabled.")
        endpoint = values.get("endpoint", "")
        agent = values.get("user_agent", "")
        url = urlsplit(endpoint)
        if url.scheme != "https" or not url.hostname or url.query or url.fragment or url.username:
            raise ValueError("Invalid endpoint")
        if not isinstance(agent, str) or len(agent) < 10 or "\n" in agent or "\r" in agent:
            raise ValueError("Invalid application identification")
        return endpoint, agent
    except (OSError, ValueError, TypeError, AttributeError):
        raise GeocodingError("Address lookup is not configured correctly.") from None


def clean(value, limit=1000):
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def normalize(values):
    if not isinstance(values, dict) or values.get("error"):
        raise GeocodingError("No nearby address was found for this position.", 404)
    fields = values.get("address")
    fields = fields if isinstance(fields, dict) else {}
    road = next((clean(fields.get(key), 250) for key in
                 ("road", "pedestrian", "residential", "footway", "path") if clean(fields.get(key))), "")
    number = clean(fields.get("house_number"), 40)
    street = f"{number} {road}".strip() if road else ""
    city = next((clean(fields.get(key), 150) for key in
                 ("city", "town", "village", "municipality", "borough", "hamlet") if clean(fields.get(key))), "")
    state = clean(fields.get("state"), 150)
    postcode = clean(fields.get("postcode"), 40)
    label = clean(values.get("display_name")) or ", ".join(part for part in (street, city, state, postcode) if part)
    if not label:
        raise GeocodingError("No nearby address was found for this position.", 404)
    return dict(label=label, street=street, city=city, state=state, postcode=postcode,
                source="OpenStreetMap / Nominatim")


def apply_backoff(db_path, headers):
    now = time.time()
    retry = headers.get("Retry-After", "") if headers else ""
    try:
        until = now + max(0, float(retry))
    except (TypeError, ValueError):
        try:
            until = parsedate_to_datetime(retry).timestamp()
        except (TypeError, ValueError, OverflowError):
            until = now + 60
    with connect(db_path) as db:
        db.execute("UPDATE geocoding_state SET last_request = MAX(last_request, ?) WHERE id = 1", (until,))


def lookup_address(db_path, values):
    latitude, longitude, _, _ = validate_location(values)
    lat, lon = f"{latitude:.6f}", f"{longitude:.6f}"
    endpoint, agent = settings()
    now = time.time()
    # BEGIN IMMEDIATE serializes the cache/rate decision across request threads
    # and processes using this same database. There are no queued network calls.
    with connect(db_path) as db:
        db.execute("BEGIN IMMEDIATE")
        cached = db.execute("""SELECT result, fetched_at FROM address_cache
            WHERE endpoint = ? AND latitude = ? AND longitude = ?""", (endpoint, lat, lon)).fetchone()
        if cached and now - cached["fetched_at"] < CACHE_LIFETIME:
            return {**json.loads(cached["result"]), "cached": True}
        last = db.execute("SELECT last_request FROM geocoding_state WHERE id = 1").fetchone()[0]
        if now - last < REQUEST_INTERVAL:
            raise GeocodingError("Address service is busy. Wait a moment before trying again.", 429)
        db.execute("UPDATE geocoding_state SET last_request = ? WHERE id = 1", (now,))

    url = endpoint + "?" + urlencode(dict(lat=lat, lon=lon, format="jsonv2",
                                        addressdetails=1, zoom=18, **{"accept-language": "en"}))
    request = Request(url, headers={"User-Agent": agent, "Accept": "application/json"})
    try:
        # No automatic retries, background polling, autocomplete or bulk lookup.
        with urlopen(request, timeout=10, context=ssl.create_default_context(cafile=certifi.where())) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise GeocodingError("The address response was too large. Please try later.")
        result = normalize(json.loads(raw))
    except HTTPError as error:
        if error.code in (429, 503):
            apply_backoff(db_path, error.headers)
        raise GeocodingError("The address service is unavailable or busy. Please try later.") from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise GeocodingError("Could not reach the address service. Check your connection or try later.") from None
    result["lookup_id"] = str(uuid4())
    with connect(db_path) as db:
        # Preserve the cache identifier for report-save validation on refreshes.
        existing = db.execute("SELECT lookup_id FROM address_cache WHERE endpoint = ? AND latitude = ? AND longitude = ?",
                              (endpoint, lat, lon)).fetchone()
        if existing:
            result["lookup_id"] = existing["lookup_id"]
        db.execute("""INSERT INTO address_cache VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(endpoint, latitude, longitude) DO UPDATE SET
            result = excluded.result, fetched_at = excluded.fetched_at""",
            (result["lookup_id"], endpoint, lat, lon, json.dumps(result), time.time()))
    return {**result, "cached": False}
