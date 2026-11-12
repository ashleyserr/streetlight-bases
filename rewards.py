"""Simple game rules. Every condition earns the same points."""
from artwork import ICONS

POINTS_PER_REPORT = 10
BADGES = ((1, "First Report"), (3, "Community Helper"), (5, "Base Champion"),
          (10, "Neighborhood Scout"), (20, "Streetlight Explorer"), (50, "Community Legend"))
AVATARS = {name: ICONS[name] for name in ("sun", "leaf", "star", "compass")}


def get_rewards(report_count):
    points = report_count * POINTS_PER_REPORT
    badges = [name for threshold, name in BADGES if report_count >= threshold]
    return {
        "points": points,
        "level": points // 50 + 1,
        "level_progress": points % 50,
        "next_level": 50 - points % 50,
        "badges": badges,
    }
