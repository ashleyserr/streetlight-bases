"""Format addresses and clearly distinguish reporter corrections from provider data."""
from validation import text_field


def format_address(values):
    region = " ".join(part for part in (values.get("state"), values.get("postcode")) if part)
    return ", ".join(part for part in (values.get("street"), values.get("city"), region) if part) or values.get("label", "")


def apply_correction(original, values):
    if not isinstance(values, dict):
        raise ValueError("Invalid address correction.")
    limits = {"street": 250, "city": 150, "state": 150, "postcode": 40}
    corrected = {key: text_field(values, key, limit, required=False) for key, limit in limits.items()}
    if not corrected["street"] and not corrected["city"]:
        raise ValueError("Enter at least a street or city for the corrected address.")
    return {**corrected, "label": format_address(corrected), "edited": True,
            "source": "Reporter-corrected address (device coordinates unchanged)",
            "original_lookup": original or None}
