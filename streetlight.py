"""Run the local app with: python3 streetlight.py"""
import argparse
from http.server import ThreadingHTTPServer
from pathlib import Path

from database import init_database
from server import make_handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", type=Path,
                        default=Path(__file__).resolve().parent / "data" / "streetlight.sqlite3")
    args = parser.parse_args()
    init_database(args.db)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.db))
    print(f"Open http://127.0.0.1:{server.server_port}", flush=True)
    print("Keep this terminal open. Press Control+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
