# Free temporary phone testing

This app supports Cloudflare Quick Tunnels for small temporary tests. No
Cloudflare account, domain, credit card or paid plan is required. The provider
does not guarantee uptime, and creates a new hostname when the tunnel restarts.
Official documentation: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/.

## Start on this Mac

The provided Start_Phone_Test.command helper uses the downloaded official
cloudflared executable in the project workspace and the existing Python virtual
environment. Keep the Mac awake, online and running while testing. The phone can
use either Wi-Fi or mobile data; it does not need to be on the same Wi-Fi network.

Alternatively, from the app folder:

    python phone_test.py --cloudflared /path/to/cloudflared

The launcher prints an https://...trycloudflare.com link. Open it in Safari or
Chrome on your phone, allow camera and location, then test a new report. It uses
port 8001 and data/phone-test.sqlite3, separate from normal Mac reports. Guest
profiles are per browser, so the phone starts with a new guest profile.

## Stop

Press Control+C in the launcher terminal, or run from the app folder:

    python phone_test.py --stop

Stopping closes the app test server and tunnel together. A Stop_Phone_Test.command
helper is also provided. No startup service or permanent deployment is installed.

## What is exposed

Anyone with the temporary URL can open the app and create a guest profile.
Guest report/photo access still uses the app's per-browser profile cookie. This
is for a small test, not a production service. Use practice reports. Traffic
passes through Cloudflare; the address and map providers keep their own usage
policies. Do not publish this temporary URL in the repository.

server.py accepts the exact HTTPS origin passed through STREETLIGHT_PUBLIC_ORIGIN
by the launcher and uses Secure cookies for that origin. It does not trust arbitrary
forwarding headers or allow wildcard origins. Direct localhost operation remains
available. The server stays bound to 127.0.0.1; no router port forwarding is needed.

## GitHub files

Commit server.py, phone_test.py, test_https.py, .gitignore and this document.
Do not commit data/, temporary URLs, databases, cloudflared binaries or virtual
environments. Other team members can install their own cloudflared and use the
generic launcher command above. Local .command helpers contain Mac-specific paths.
