# Streetlight Bases

A streetlight-base reporting app with camera photos, device location, condition ratings, and report history. Users can compare reference photos for Excellent, Fair, and 
Bad conditions. Robot avatars, points, and badges make reporting more engaging.

## Run on a Mac

You need Python 3 and VS Code installed. If Python is missing, download it from [python.org](https://www.python.org/downloads/).

1. Open the repository on GitHub and select the **chhiring-app-update** branch.
2. Click **Code → Download ZIP**, then unzip the download.
3. In VS Code, select **File → Open Folder**. Open the extracted folder containing `streetlight.py` and `requirements.txt`.
4. Select **Terminal → New Terminal**. Run these commands one at a time:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   python streetlight.py
   ```

5. Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in Safari or Chrome.
6. Allow camera and location when asked. Keep Terminal open while testing. Press **Control+C** to stop the app.

To run it again later, open the same project folder and a new Terminal, then run:

```bash
source .venv/bin/activate
python streetlight.py
```

## Test on a phone using your own Mac

The app runs on your Mac, and your phone opens a temporary HTTPS link. You do not install Python on your phone.

1. Complete the Mac setup above. If the app is still running in Terminal, press **Control+C**. Stay in the project folder with `.venv` activated.
2. Install `cloudflared` once. If Homebrew is installed, run:

   ```bash
   brew install cloudflared
   ```

   If `brew` is not found, follow the [Homebrew installation instructions](https://brew.sh/), including its Next steps, then reopen Terminal in the project folder and activate
   `.venv` again. Cloudflare also provides [official Mac downloads](https://developers.cloudflare.com/tunnel/downloads/).

4. Start the phone test:

   ```bash
   python phone_test.py
   ```

5. Wait for **PHONE TEST LINK** in Terminal. Copy the full HTTPS link shown beside it.
6. Open that link in Safari or Chrome on your phone. Allow camera and location.
7. Keep your Mac awake, connected to the internet, and the phone-test Terminal running. Press **Control+C** in that Terminal to stop the test.

The link changes when you restart the test. Anyone with the link can open the test app, so share it only with your testing group. Your phone can use Wi-Fi or mobile data; it 
does not have to use the same network as your Mac. These are temporary tests, not permanent hosting. See [Cloudflare's Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

## Common problems

- **Cannot find `requirements.txt` or `streetlight.py`:** Open the extracted app folder in VS Code before opening Terminal.
- **Phone-test port already in use:** Stop the earlier phone test, or run `python phone_test.py --port 8002` to use another available port.
- **`cloudflared` not found:** Install it as described above. If you downloaded the executable manually, supply its location with `python phone_test.py --cloudflared /path/to/cloudflared`,
- replacing the example path with your actual executable's path.
- 
- **Camera or location denied:** Allow access in your browser and device settings, then reload the page. On your phone, use the HTTPS link rather than the Mac's `127.0.0.1` address.
- 
- **Different reports on Mac and phone:** Guest profiles belong to each browser. Phone testing also uses a separate database from the normal Mac app.

## Notes and credits

Internet access is needed for map tiles, address lookup, and phone links. Location accuracy depends on the device, and nearby addresses may be incomplete. Reports are saved in this app; they are not automatically submitted to NYC DOT.

See [MAPS_AND_CREDITS.md](MAPS_AND_CREDITS.md) for map, library, and reference-photo credits. Keep the included Leaflet license and map attribution.
