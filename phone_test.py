"""Create a free, temporary HTTPS link for phone testing. No account required."""
import argparse
import json
import os
from pathlib import Path
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cloudflared", default=shutil.which("cloudflared"))
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--stop", action="store_true")
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    data = folder / "data"
    data.mkdir(exist_ok=True)
    stop_file = data / "phone-test.stop"
    state_file = data / "phone-test.json"
    if args.stop:
        stop_file.write_text("stop\n")
        print("Stop requested. The phone-testing link should close within a few seconds.")
        return
    if not args.cloudflared or not Path(args.cloudflared).is_file():
        parser.error("Install cloudflared or supply its file path using --cloudflared.")
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port between 1 and 65535.")
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", args.port))
        except OSError:
            parser.error("The phone-test port is already in use. Stop the previous phone test or choose another --port.")
    # Only removes the previous stop request created by this launcher.
    stop_file.unlink(missing_ok=True)
    tunnel = server = None
    try:
        command = [args.cloudflared, "tunnel",
                   "--url", f"http://127.0.0.1:{args.port}",
                   "--no-autoupdate", "--protocol", "http2"]
        tunnel = subprocess.Popen(command, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True)
        messages = queue.Queue()
        def read_logs():
            for line in tunnel.stdout:
                messages.put(line)
        threading.Thread(target=read_logs, daemon=True).start()
        print("Creating a free Cloudflare Quick Tunnel. No account or billing setup.", flush=True)
        public_url = None
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline and tunnel.poll() is None:
            try:
                line = messages.get(timeout=1)
            except queue.Empty:
                continue
            match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if match:
                public_url = match.group(0)
                break
            if "ERR" in line:
                print(line.strip(), flush=True)
        if not public_url:
            raise RuntimeError("The tunnel did not provide a link. Check your internet connection and try again.")
        environment = os.environ.copy()
        environment["STREETLIGHT_PUBLIC_ORIGIN"] = public_url
        server = subprocess.Popen([sys.executable, str(folder / "streetlight.py"),
                                   "--port", str(args.port),
                                   "--db", str(data / "phone-test.sqlite3")],
                                  cwd=folder, env=environment)
        state_file.write_text(json.dumps({"url": public_url, "port": args.port}, indent=2))
        print("\nPHONE TEST LINK: " + public_url, flush=True)
        print("Open this link in Safari or Chrome on your phone and allow camera/location.", flush=True)
        print("Anyone with the link can open the test app. This uses a separate phone-test database.", flush=True)
        print("Keep your Mac awake and connected. Control+C stops both the app and tunnel.", flush=True)
        print("Or run: python phone_test.py --stop", flush=True)
        while server.poll() is None and tunnel.poll() is None:
            if stop_file.exists():
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for process in (server, tunnel):
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        state_file.unlink(missing_ok=True)
        stop_file.unlink(missing_ok=True)
        print("Phone test stopped. The temporary link is closed.", flush=True)


if __name__ == "__main__":
    main()
