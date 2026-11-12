# Maps and artwork

The app uses Leaflet 1.9.4, under BSD-2-Clause. Its complete license is in
static/vendor/leaflet/LICENSE. Keep that file and library notices when distributing.
Pillow is installed separately using requirements.txt; its MIT-CMU license is at
https://github.com/python-pillow/Pillow/blob/main/LICENSE. Preserve its notices
if redistributing Pillow with a packaged application.

OpenStreetMap map data is under ODbL. Keep the visible linked
© OpenStreetMap contributors credit: https://www.openstreetmap.org/copyright.
Showing a basemap does not by itself require publishing this app's Python code.
The app stores users' own observations separately; it does not edit the OSM database.
Any future OSM-derived database needs a separate review of ODbL obligations.

Public tiles at tile.openstreetmap.org are a community service, not unlimited
hosting. Follow https://operations.osmfoundation.org/policies/tiles/.
No bulk download, offline tile archive, prefetch feature or proxy is included.
Browser tile caching is left intact. The response policy
strict-origin-when-cross-origin permits origin-only referrers to the tile service
without exposing report paths. The tile provider receives map-area requests.
Availability is not guaranteed; coordinates still display if tile loading fails.

To change providers, edit static/map-config.js: tileUrl, maxZoom and attribution.
Review that provider's terms before using it. The current OSM tile endpoint does
not require an API key; no paid mapping SDK or billing account is configured.
Production hosting, scale and privacy require a deployment review.

The interface uses system fonts, CSS shapes, and original SVG drawings in artwork.py.
No paid font, stock artwork or purchased theme is bundled. Keep third-party notices
separate from the project's own ownership/license decision. The Base Quest name
has not undergone trademark clearance.

Legacy index.html and upload.php are preserved from the team repository. upload.php
closely matches the W3Schools upload tutorial; confirm reuse terms with the team
before a commercial handoff. These files are not used by the Python server.

Nearby-address lookup now also uses Nominatim on user request. Its OSM-derived
results are saved with reports under the applicable ODbL terms. See
ADDRESS_LOOKUP.md for attribution, caching, app-wide limits, provider changes
and privacy. certifi supplies certificates under MPL-2.0 and is installed
separately by requirements.txt.
