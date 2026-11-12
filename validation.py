"""Check report fields and decode real image files on the server."""
import base64
import binascii
import hashlib
import io
import math
import time
from uuid import UUID

from PIL import Image, ImageOps, UnidentifiedImageError

CONDITIONS = ("Excellent", "Fair", "Bad condition")
MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_LOCATION_AGE = 10 * 60
Image.MAX_IMAGE_PIXELS = 30_000_000


def text_field(values, name, limit, required=True):
    value = values.get(name, "")
    if not isinstance(value, str):
        raise ValueError(f"Invalid {name}.")
    value = value.strip()
    if (required and not value) or len(value) > limit:
        raise ValueError(f"{name.capitalize()} must contain 1 to {limit} characters.")
    return value


def validate_location(values):
    if any(isinstance(values.get(key), bool) for key in ("latitude", "longitude", "accuracy", "captured_at")):
        raise ValueError("The location reading is invalid. Refresh location.")
    try:
        latitude = float(values["latitude"])
        longitude = float(values["longitude"])
        accuracy = float(values["accuracy"])
        captured_at = float(values["captured_at"])
    except (KeyError, ValueError, TypeError):
        raise ValueError("Capture your device location before submitting.") from None
    if not all(math.isfinite(n) for n in (latitude, longitude, accuracy, captured_at)):
        raise ValueError("The location reading is invalid. Refresh location.")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("The coordinates are invalid. Refresh location.")
    if accuracy <= 0:
        raise ValueError("The location accuracy is invalid. Refresh location.")
    age = time.time() - captured_at / 1000
    if age > MAX_LOCATION_AGE or age < -60:
        raise ValueError("Your location reading expired. Refresh location.")
    return latitude, longitude, accuracy, captured_at


def decode_photo(data_url, required=True):
    if not data_url and not required:
        return None
    if not isinstance(data_url, str) or not data_url.startswith("data:image/"):
        raise ValueError("Choose a main photo in JPEG, PNG or WebP format.")
    try:
        header, encoded = data_url.split(",", 1)
        if not header.endswith(";base64"):
            raise ValueError()
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("The photo could not be read. Choose it again.") from None
    if not raw or len(raw) > MAX_PHOTO_BYTES:
        raise ValueError("Each photo must be no larger than 5 MB.")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in ("JPEG", "PNG", "WEBP"):
                raise ValueError("Use a JPEG, PNG or WebP photo.")
            if image.width * image.height > Image.MAX_IMAGE_PIXELS:
                raise ValueError("This photo is too large. Choose one under 30 megapixels.")
            image.load()
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((2048, 2048))
            # A fresh image omits embedded camera and GPS metadata.
            clean = Image.new("RGB", image.size)
            clean.paste(image)
            output = io.BytesIO()
            clean.save(output, format="JPEG", quality=88)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError("The file is not a readable photo. Choose another image.") from None
    return output.getvalue()


def validate_report(values):
    if not isinstance(values, dict):
        raise ValueError("Invalid report.")
    try:
        request_id = str(UUID(values.get("request_id", "")))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Reload the report page and try again.") from None
    condition = text_field(values, "condition", 20)
    if condition not in CONDITIONS:
        raise ValueError("Choose Excellent, Fair or Bad condition.")
    notes = text_field(values, "notes", 500, required=False)
    if values.get("location_confirmed") is not True:
        raise ValueError("Confirm your device location before saving the report.")
    location = validate_location(values)
    main_photo = decode_photo(values.get("main_photo"))
    close_photo = decode_photo(values.get("close_photo"), required=False)
    photo_hash = hashlib.sha256(main_photo).hexdigest()
    return request_id, condition, notes, location, main_photo, close_photo, photo_hash
