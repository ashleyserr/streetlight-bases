# Streetlight Bases

A streetlight-base reporting app with camera photos, device location, condition ratings, and report history. Users can compare reference photos for Excellent, Fair, and Bad conditions. Robot avatars, points, and badges make reporting more engaging.

## Download and open the project

You need Python 3 installed. If it is missing, download it from [python.org](https://www.python.org/downloads/). VS Code is optional; the steps below use Mac Terminal.

1. Open the repository on GitHub and select the **chhiring-app-update** branch.
2. Click **Code → Download ZIP**, then unzip the download.
3. Find the extracted folder containing `streetlight.py` and `requirements.txt`.
4. Open **Terminal** on your Mac.
5. Type `cd`, press **Space**, drag the extracted project folder into Terminal, then press **Return**.

Whenever you open a new Terminal, repeat step 5 before running the app commands.

## Run on a Mac — first time

Run these commands one at a time in the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python streetlight.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in Safari or Chrome. Allow camera and location when asked.

Keep Terminal open while using the app. Press **Control+C** to stop it.

## Run on a Mac — later times

Open Terminal in the same project folder, then run:

```bash
source .venv/bin/activate
python streetlight.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). You do not need to recreate the environment or reinstall the packages for each test.

## Phone setup — first time only

Complete the first-time Mac setup above. If the app is still running, press **Control+C** before entering more commands.

Run this block in the project folder. It downloads and extracts the correct Cloudflare tool for your Mac. Homebrew is not required.

```bash
streetlight_arch="$(uname -m)"
streetlight_arch="${streetlight_arch/x86_64/amd64}"

curl --fail --location --output cloudflared.tgz "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-darwin-${streetlight_arch}.tgz"

tar -xzf cloudflared.tgz cloudflared
chmod +x ./cloudflared
```

Keep the extracted `cloudflared` file in the project folder. These are the [official Cloudflare downloads](https://developers.cloudflare.com/tunnel/downloads/).

## Start the phone test — first time and later times

Open Terminal in the project folder and run:

```bash
source .venv/bin/activate
python phone_test.py --cloudflared ./cloudflared --port 8002
```

1. Wait for **PHONE TEST LINK** in Terminal.
2. Copy the full HTTPS link shown beside it.
3. Open that link in Safari or Chrome on your phone.
4. Allow camera and location when asked.

The same HTTPS link also works on your Mac. You do not install Python on your phone.

Keep your Mac awake, connected to the internet, and Terminal open. Press **Control+C** to stop the test. A new link is created when you restart it.

For later tests, skip the setup and download commands. Run only the two commands under this section.

Anyone with the link can open the test app, so share it only with your testing group. Your phone can use Wi-Fi or mobile data and does not need to be on the same network as your Mac. This is temporary testing, not permanent hosting. See [Cloudflare's Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

## Common problems

- **Cannot find `requirements.txt` or `streetlight.py`:** Open Terminal in the extracted project folder using the `cd` and drag-and-drop steps above.
- **Terminal does not accept the next command:** If the app is running, press **Control+C** first and wait for the command prompt.
- **Phone-test port already in use:** Stop the earlier phone test, or change `--port 8002` to `--port 8003` in the full phone-test command.
- **`cloudflared` not found:** Make sure the extracted `cloudflared` file is inside the project folder, then use the full command including `--cloudflared ./cloudflared`.
- **The tunnel did not provide a link:** Cloudflare may be temporarily unavailable. Wait a few minutes and retry the phone-test command. If it keeps failing, save the complete Terminal output for troubleshooting.
- **Camera or location denied:** Allow access in your browser and device settings, then reload the page. On your phone, use the HTTPS link rather than the Mac's `127.0.0.1` address.
- **Different reports on Mac and phone:** Guest profiles belong to each browser. Phone testing also uses a separate database from the normal Mac app.

## Notes and credits

Internet access is needed for map tiles, address lookup, and phone links. Location accuracy depends on the device, and nearby addresses may be incomplete. Reports are saved in this app; they are not automatically submitted to NYC DOT.

See [MAPS_AND_CREDITS.md](MAPS_AND_CREDITS.md) for map, library, and reference-photo credits. Keep the included Leaflet license and map attribution.
