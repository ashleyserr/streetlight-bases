"""Original SVG line drawings for avatars and milestone badges."""
def icon(drawing):
    return ('<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" '
            'stroke-width="3" stroke-linecap="round" stroke-linejoin="round" '
            'aria-hidden="true" focusable="false">' + drawing + '</svg>')

ICONS = {
    "sun": icon('<circle cx="32" cy="32" r="13" fill="#ffd76a"/><path d="M32 5v6m0 42v6M5 32h6m42 0h6M13 13l5 5m28 28 5 5M13 51l5-5m28-28 5-5"/><path d="M26 31h1m10 0h1m-12 7q6 6 12 0"/>'),
    "leaf": icon('<path d="M49 11C18 9 9 23 15 40c8 20 39 13 34-29Z" fill="#a7e8b4"/><path d="M16 52 42 23M27 41l-3-12m12 3 10 1"/>'),
    "star": icon('<path d="m32 6 8 17 18 3-13 13 3 19-16-9-16 9 3-19L6 26l18-3Z" fill="#ffd76a"/><path d="M26 31h1m10 0h1m-11 7q5 5 10 0"/>'),
    "compass": icon('<circle cx="32" cy="32" r="25" fill="#b7e8ff"/><path d="m43 20-7 17-16 7 7-17Z" fill="#8b7bea"/><circle cx="32" cy="32" r="3" fill="white"/><path d="M32 8v5m0 38v5M8 32h5m38 0h5"/>'),
    "camera": icon('<path d="M9 22h12l5-8h13l5 8h11v29H9Z" fill="#b7e8ff"/><circle cx="32" cy="36" r="10" fill="white"/><path d="M46 28h2"/>'),
    "heart": icon('<path d="M32 53 11 33C-2 17 22 4 32 21 42 4 66 17 53 33Z" fill="#ffbdc8"/>'),
    "shield": icon('<path d="M32 7 53 16v17c0 13-21 24-21 24S11 46 11 33V16Z" fill="#b9eec5"/><path d="m22 32 7 7 14-16"/>'),
    "flag": icon('<path d="M16 57V9m1 3c14-10 22 10 34 0v25c-13 10-23-10-34 0" fill="#d9caff"/>'),
    "trophy": icon('<path d="M21 10h22v15c0 20-22 20-22 0Z" fill="#ffd76a"/><path d="M21 16H10v6c0 9 9 13 14 13m19-19h11v6c0 9-9 13-14 13M32 40v13m-12 3h24"/>'),
    "crown": icon('<path d="m8 19 13 10 11-17 11 17 13-10-7 31H15Z" fill="#ffd76a"/><path d="M16 56h32M26 40h12"/>'),
}

BADGE_ICONS = ("camera", "heart", "shield", "compass", "flag", "crown")
