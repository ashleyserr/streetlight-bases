"""Small helpers for filling HTML templates with safely escaped text."""
import html
import re
from pathlib import Path

from artwork import ICONS, BADGE_ICONS
from rewards import AVATARS, BADGES, get_rewards

TEMPLATE_FOLDER = Path(__file__).resolve().parent / "templates"


def escape(value):
    return html.escape(str(value), quote=True)


def render(template_name, **values):
    page = (TEMPLATE_FOLDER / template_name).read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda match: str(values.get(match[1], "")), page).encode()


def report_cards(reports):
    if not reports:
        return '<p class="empty">Your first report starts here. Photograph a base and record its condition.</p>'
    cards = []
    for report in reports:
        number = report["id"]
        cards.append(f'''<a class="report-card" href="/report/{number}">
            <img src="/photo/{number}/main" alt="Streetlight photograph for report {number}">
            <div><small>REPORT #{number}</small><h3>{escape(report['condition'])}</h3>
            <p>{escape(report['created_at'])}</p><span>View report ↗</span></div></a>''')
    return "".join(cards)


def home_values(profile, reports):
    rewards = get_rewards(len(reports))
    badges = "".join(f'<li class="{"earned" if name in rewards["badges"] else "locked"}">'
                     f'<span class="badge-art badge-{index}">{ICONS[BADGE_ICONS[index]]}</span><strong>{escape(name)}</strong><small>{threshold} report(s)'
                     f' · {"Earned" if name in rewards["badges"] else "Locked"}</small></li>'
                     for index, (threshold, name) in enumerate(BADGES))
    return dict(nickname=escape(profile["nickname"]), avatar=AVATARS[profile["avatar"]],
                report_count=len(reports), badge_cards=badges,
                next_badge=next((f"{threshold - len(reports)} more report(s) to {name}" for threshold, name in BADGES if threshold > len(reports)), "All milestone badges unlocked!"), **rewards)


def address_fields(serialized):
    import json
    if not serialized:
        return ""
    values = json.loads(serialized)
    labels = (("street", "Street"), ("city", "City / town"), ("state", "State"), ("postcode", "ZIP / postal code"))
    return '<dl class="address-fields">' + "".join(
        f'<div><dt>{label}</dt><dd>{escape(values.get(key) or "Not available")}</dd></div>'
        for key, label in labels) + '</dl>'
