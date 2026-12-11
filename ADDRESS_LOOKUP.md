# Nearby address lookup

## Using the app

After installing dependencies with `python -m pip install -r requirements.txt`, start the app normally. On a new report:

1. Allow device location access. Opening the report starts one nearby-address lookup after a device reading arrives.
2. Check the automatically filled street, city/town, state/region and ZIP/postal code. Clicking the map pin shows the address too.
3. If needed, choose Edit address and correct the text. This never edits the device coordinates. State and postal code can be left blank where not applicable.
4. Press Confirm Your Location. This applies any text correction and confirms the captured coordinates together.
5. Review shows the report address, its source, device coordinates, plain-language precision and capture time. Saving preserves the same address.

Refresh device position is a secondary text control. It clears the previous address and confirmation and starts one new lookup. There is no continuous tracking or periodic address lookup. After a service failure, a Retry address lookup link appears; users may also enter/correct an address or save confirmed coordinates without one. Corrections are labeled reporter-corrected, with any original provider result retained in the record. The entered address is not sent to the address service or presented as independently verified.

Missing fields say Not available; the app does not invent a street or ZIP code. An in-flight lookup cannot overwrite an edit or a refreshed reading. This app has no geographic restriction, but address availability and field structure vary by country and provider coverage. It cannot guarantee an exact streetlight address.

## Free community service and operating rules

This project deliberately uses the public Nominatim service for a small demo.
Read https://operations.osmfoundation.org/policies/nominatim/ before operating it.
There is no usage fee or billing account. Capacity and availability are limited.

- Opening a report or explicitly refreshing its device position triggers one lookup. A failed lookup may be retried by pressing its retry link. There is no polling, autocomplete, batch lookup, background tracking or automatic retry.
- A SQLite rate gate spaces outgoing attempts at least 1.1 seconds apart across
  threads/processes sharing the same app database. Busy requests return an error
  instead of being queued. The app respects HTTP 429/503 Retry-After backoff.
- Successful results are cached for seven days per endpoint and coordinates
  rounded to six decimal places. Report addresses remain saved independently.
- All users of the application must collectively comply with the service's
  one-request-per-second maximum. Use one app deployment/shared database for this
  demo; multiple independent copies do not share this rate gate. Do not scale or
  distribute many active installations against the public endpoint.
- Requests identify the project with its repository URL. Only coordinates and
  lookup options are sent, not the nickname, photos or notes. Do not submit
  private/confidential positions or personal information to this public service.
- Keep the visible linked OpenStreetMap address attribution. Returned data is
  under ODbL, not owned exclusively by the project. Review ODbL obligations before
  publishing a database containing these results or scaling collection.

## Changing or disabling the provider

Edit geocoding-config.json. It is read for every lookup, so no code update or
server restart is required. Set enabled to false to disable new lookups. Change
endpoint to a compatible HTTPS Nominatim instance and use an appropriate
user_agent identifying your operation. STREETLIGHT_GEOCODING_CONFIG can point to
an alternate operator-managed configuration file. This configuration is not
served to the browser. If switching to non-OSM data, update attribution and
normalization too; arbitrary providers are not automatically compatible.

## Implementation and dependencies

- geocoding.py handles provider requests, normalization, caching and throttling.
- database.py adds address columns to existing v2 databases, preserving reports.
- Report saving resolves a server-side cache ID and checks that its coordinates
  match the report; it does not trust arbitrary address text from the browser.
- certifi supplies CA certificates for verified HTTPS. Certificate checking is
  never disabled. It is installed by requirements.txt under its MPL-2.0 terms:
  https://github.com/certifi/python-certifi/blob/master/LICENSE.
- Old reports remain valid and show that no address lookup was saved.

The included automated tests mock the address provider. A separate development
check successfully looked up one fixed public point in Newark; no user's actual
position was used. Browser tests used that cached result and simulated device
coordinates and map tiles. Public-service availability on another network is
not guaranteed.
