# Camera and location

## Reporting flow

1. Photos: choose Back or Front camera, open the preview, take shots and select
   Use This Photo. A device may have only one camera; the browser chooses the
   closest supported camera. Switching stops the previous stream. Existing-photo
   file pickers are removed. Choose Main streetlight photo or Damage close-up
   before capturing; both use the camera. HTTPS or localhost is required.
2. Device location: the page automatically requests a fresh device position.
   Allow permission, check the map marker and accuracy circle, then press
   Confirm Your Location. The nearby address fills automatically. Edit address
   corrects text only, without changing captured coordinates. Refresh device position requests a new position and clears
   the previous confirmation and marker.
3. Observation: View condition photos opens a three-photo reference guide.
   Select a condition yourself, add optional notes and review the report.
   Opening the guide never chooses a condition for you.
4. Save: the server checks that a location was confirmed and that the reading
   is recent. Coordinates, accuracy and capture time are saved with the photos
   in SQLite and displayed again when the report is opened.

There is no manual location entry, draggable pin or NYC-only restriction.
New York and New Jersey are supported for testing. A position is the device's
estimate of where the reporter is standing, not a surveyed streetlight point.
Browser-submitted coordinates and the confirmation flag are not tamper-proof.
Location capture is one-shot, not continuous tracking. Refresh after moving.
Readings expire after ten minutes; refresh and confirm again if necessary.

## If location does not appear

- Allow location access in browser settings and enable the device's Location
  Services. Press Refresh Location.
- Use a supported browser with localhost on the computer or HTTPS on a deployed
  site. A phone opening its own localhost does not connect to your computer.
- On a computer, estimated location can be much broader than on a phone.
- The map background needs internet and obeys the map provider's policies.
- A denied, unavailable or timed-out reading blocks confirmation and submission.

## Testing

Run `python -m unittest -v` from the project folder. Tests include location
confirmation, New Jersey saving, equal points and report isolation.
Browser tests during development used simulated cameras, positions and tiles.
The production app contains no simulated readings. Actual front/back switching
and location accuracy must still be checked on the target phone and browser.
