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


# Original streetlight robots, drawn locally without an avatar service.
def robot(head, colour, accessory=""):
    return ('<svg viewBox="0 0 128 144" fill="none" xmlns="http://www.w3.org/2000/svg" '
            'aria-hidden="true" focusable="false"><g stroke="#184E48" stroke-width="3.5" '
            'stroke-linecap="round" stroke-linejoin="round">'
            '<ellipse cx="64" cy="135" rx="33" ry="5" fill="#C8E5DA" stroke="none"/>'
            '<path d="M48 112v15H37m43-15v15h11"/>'
            '<rect x="43" y="78" width="42" height="38" rx="12" fill="' + colour + '"/>'
            '<path d="M43 87 27 98l-8-9m66-2 15-12 7 4"/>'
            '<circle cx="18" cy="87" r="5" fill="#FFF5C9"/>'
            '<circle cx="109" cy="77" r="5" fill="#FFF5C9"/>'
            '<path d="M57 76v-6m14 6v-6"/>' + head +
            '<circle cx="51" cy="49" r="3.5" fill="#184E48" stroke="none"/>'
            '<circle cx="77" cy="49" r="3.5" fill="#184E48" stroke="none"/>'
            '<path d="M54 59q10 9 20 0"/>'
            '<circle cx="42" cy="57" r="4" fill="#F3B6A0" stroke="none"/>'
            '<circle cx="86" cy="57" r="4" fill="#F3B6A0" stroke="none"/>'
            '<path d="M56 94h16m-8-8v16" stroke="#FFFFFF"/>' + accessory + '</g></svg>')

ROBOTS = {
    "sun": robot('<path d="M36 33h56v25c0 19-56 19-56 0Z" fill="#FFF1AE"/>'
                 '<path d="M30 33q34-32 68 0Z" fill="#70CDB5"/><path d="M64 13V7"/>', '#70CDB5'),
    "leaf": robot('<rect x="32" y="29" width="64" height="42" rx="14" fill="#FFF1AE"/>'
                  '<path d="M39 29V20h50v9" fill="#F4BE68"/>'
                  '<path d="m28 39-9 7 9 7m72-14 9 7-9 7"/>', '#F4BE68'),
    "star": robot('<rect x="35" y="27" width="58" height="45" rx="17" fill="#FFF1AE"/>'
                  '<path d="M30 27h68L87 16H41Z" fill="#93BDDB"/>'
                  '<path d="M64 16V9m-6 0h12"/>', '#93BDDB'),
    "compass": robot('<rect x="32" y="28" width="64" height="44" rx="20" fill="#FFF1AE"/>'
                     '<path d="M32 37h64M64 28V17"/><circle cx="64" cy="13" r="4" fill="#70CDB5"/>',
                     '#A9C7A3', '<rect x="50" y="87" width="28" height="19" rx="5" fill="#FFFDF6"/>'
                     '<circle cx="64" cy="96" r="5" fill="#93BDDB"/>'),
}
AVATAR_NAMES = {"sun": "Beam", "leaf": "Bolt", "star": "Beacon", "compass": "Scout"}
