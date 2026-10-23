"""Local streetlight reporting and points demo.
Use fictional records. This prototype does not send anything to NYC DOT.
"""
import argparse
import html
import re
import sqlite3
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import UUID, uuid4

POINTS_PER_REPORT = 10  # Proposed demo rule, subject to team agreement.
CONDITIONS = ("Good", "Fair", "Poor")  # Matches Ashley's existing interface.


def init_database(db_path):
    """Create a local database and report table the first time the app starts."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY,
            request_id TEXT UNIQUE NOT NULL,
            user_key TEXT NOT NULL,
            nickname TEXT NOT NULL,
            location TEXT NOT NULL,
            condition TEXT NOT NULL,
            notes TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")


def validate_report(values):
    """Check input on the Python side, even if browser validation is bypassed."""
    limits = {"nickname": 40, "location": 160, "condition": 10, "notes": 500}
    clean = {}
    for field, limit in limits.items():
        value = values.get(field, "")
        if not isinstance(value, str):
            raise ValueError(f"Invalid {field}.")
        value = value.strip()
        if len(value) > limit:
            raise ValueError(f"{field.capitalize()} must be {limit} characters or fewer.")
        clean[field] = value
    if not clean["nickname"] or not clean["location"]:
        raise ValueError("Enter a nickname and location before saving.")
    if clean["condition"] not in CONDITIONS:
        raise ValueError("Choose Good, Fair or Poor.")
    try:
        clean["request_id"] = str(UUID(values.get("request_id", "")))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Reload the form and try again.") from None
    return clean


def save_report(db_path, values):
    """Save a valid report. Retrying the same submission cannot award twice."""
    report = validate_report(values)
    with sqlite3.connect(db_path) as db:
        cursor = db.execute("""INSERT INTO reports
            (request_id, user_key, nickname, location, condition, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(request_id) DO NOTHING""", (
                report["request_id"], report["nickname"].casefold(),
                report["nickname"], report["location"], report["condition"],
                report["notes"], datetime.now(timezone.utc).isoformat(timespec="seconds")))
        return cursor.rowcount == 1


def get_progress(db_path, nickname):
    """Calculate points from saved reports and return the latest five reports."""
    with sqlite3.connect(db_path) as db:
        count = db.execute("SELECT COUNT(*) FROM reports WHERE user_key = ?",
                           (nickname.strip().casefold(),)).fetchone()[0]
        recent = db.execute("""SELECT id, location, condition, created_at
            FROM reports WHERE user_key = ? ORDER BY id DESC LIMIT 5""",
                            (nickname.strip().casefold(),)).fetchall()
    if count >= 5:
        badge = "Base Champion"
    elif count >= 3:
        badge = "Community Helper"
    elif count >= 1:
        badge = "First Report"
    else:
        badge = "No badge yet"
    return count, count * POINTS_PER_REPORT, badge, recent


# This is a new demo screen, not a replacement for Ashley's index.html.
PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Streetlight Bases | Python Demo</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f3;color:#20352c;font:16px/1.5 Arial,sans-serif}
main{max-width:1080px;margin:32px auto;padding:0 28px}h1{font-size:36px;margin:4px 0 8px}
h2{font-size:22px;margin:0 0 14px}p{margin:8px 0 18px}.eyebrow{font-size:13px;letter-spacing:2px;font-weight:bold}
.notice{border-left:4px solid #7d946b;padding:10px 15px;background:#e8eee3;margin:22px 0}
.layout{display:grid;grid-template-columns:1.05fr 1fr;gap:32px}section{background:white;padding:24px;border:1px solid #d7dfd6;border-radius:8px}
label{display:block;font-weight:bold;margin:12px 0 4px}input,select,textarea,button{font:inherit}
input,select,textarea{width:100%;padding:9px;border:1px solid #9cac9f;border-radius:4px}textarea{height:68px;resize:vertical}
button{margin-top:16px;background:#28553d;color:white;padding:12px 20px;border:0;border-radius:4px;cursor:pointer}
button:hover{background:#193b29}button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid #ae8133;outline-offset:2px}
.score{font-size:48px;font-weight:bold;margin:6px 0 0}.small{font-size:13px;color:#526257}.badge{font-weight:bold;color:#28553d;font-size:22px}
.success{padding:12px;background:#e0efdd;color:#254e2a}.error{padding:12px;background:#fce5df;color:#8c2b19}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:9px 4px;border-bottom:1px solid #e1e6df;overflow-wrap:anywhere}
hr{border:0;border-top:1px solid #d7dfd6;margin:22px 0}a{color:#28553d}.footer{margin-top:20px;font-size:13px;color:#526257}
@media(max-width:760px){main{padding:0 16px;margin:20px auto}.layout{grid-template-columns:1fr}h1{font-size:29px}}
</style></head><body><main>
<div class="eyebrow">STUDENT PROJECT / PYTHON PROTOTYPE</div>
<h1>Streetlight Base Reporting</h1><p>Save a practice observation and try the participation points feature.</p>
<div class="notice">Local demo only. Use fictional locations. Reports stay on this computer and do not go to NYC DOT.</div>
{message}<div class="layout"><section><h2>New practice report</h2>
<form action="/report" method="post">
<input type="hidden" name="request_id" value="{request_id}">
<label for="nickname">Demo nickname</label><input id="nickname" name="nickname" maxlength="40" required value="{nickname}" placeholder="e.g. Chhiring Demo">
<label for="location">Location description</label><input id="location" name="location" maxlength="160" required value="{location}" placeholder="e.g. Sample Block A, test location">
<label for="condition">Observed condition</label><select id="condition" name="condition" required>{options}</select>
<label for="notes">Notes <span class="small">(optional)</span></label><textarea id="notes" name="notes" maxlength="500">{notes}</textarea>
<button type="submit">Save report + earn 10 points</button>
</form></section><section><h2>Your demo progress</h2>
<p class="small">{progress_name}</p><div class="score">{points} <span style="font-size:20px;font-weight:normal">points</span></div>
<p>{count} saved practice report(s)</p><p class="badge">{badge}</p>
<p class="small">Proposed badges: 1 report = First Report; 3 = Community Helper; 5 = Base Champion. Every condition earns the same points.</p>
<hr><h2>Recent reports</h2>{reports}
<p class="small">To reload your progress later, enter the same nickname <a href="/?{progress_query}">here</a> and click Show progress.</p>
<form method="get" action="/"><label for="lookup">Find demo progress</label><input id="lookup" name="name" maxlength="40" required value="{nickname}"><button type="submit">Show progress</button></form>
</section></div><p class="footer">Early demo: no photo upload, user accounts or connection to the team's HTML page yet. Nicknames identify demo records only.</p>
</main></body></html>"""


def render_page(db_path, nickname="", message="", values=None):
    """Build the browser page. Escape user text so it cannot run as HTML."""
    values = values or {}
    count, points, badge, recent = get_progress(db_path, nickname)
    options = '<option value="">Choose a condition</option>'
    for condition in CONDITIONS:
        selected = " selected" if condition == values.get("condition") else ""
        options += f'<option{selected}>{condition}</option>'
    rows = "".join(f"<tr><td>#{r[0]}</td><td>{html.escape(r[1])}</td>"
                   f"<td>{html.escape(r[2])}</td></tr>" for r in recent)
    reports = ("<table><thead><tr><th>ID</th><th>Location</th><th>Condition</th>"
               f"</tr></thead><tbody>{rows}</tbody></table>" if rows else
               '<p class="small">No saved reports for this nickname yet.</p>')
    # CSS uses braces too, so replace only named page placeholders.
    replacements = dict(message=message, request_id=str(uuid4()),
                        nickname=html.escape(nickname, quote=True),
                        location=html.escape(values.get("location", ""), quote=True),
                        notes=html.escape(values.get("notes", "")), options=options,
                        progress_name=html.escape(nickname or "Save your first practice report to begin."),
                        points=str(points), count=str(count), badge=badge,
                        reports=reports,
                        progress_query=html.escape(urlencode({"name": nickname}), quote=True))
    page = re.sub(r"\{([a-z_]+)\}",
                  lambda match: replacements.get(match.group(1), match.group(0)), PAGE)
    return page.encode("utf-8")


def make_handler(db_path):
    class Handler(BaseHTTPRequestHandler):
        def send_page(self, content, status=200):
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path != "/":
                self.send_error(404)
                return
            query = parse_qs(url.query)
            nickname = query.get("name", [""])[0].strip()[:40]
            message = '<p class="success" role="status">Practice report saved. Your progress is shown below.</p>' if query.get("saved") == ["1"] else ""
            self.send_page(render_page(db_path, nickname, message))

        def do_POST(self):
            if self.path != "/report":
                self.send_error(404)
                return
            # Accept only this local page's form posts.
            origin = self.headers.get("Origin")
            if origin and origin != f"http://{self.headers.get('Host')}":
                self.send_error(403)
                return
            values = {}
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 8192:
                    raise ValueError("The submitted form is too large or empty.")
                if self.headers.get_content_type() != "application/x-www-form-urlencoded":
                    raise ValueError("Use the report form to submit your observation.")
                body = self.rfile.read(length).decode("utf-8")
                fields = parse_qs(body, keep_blank_values=True, max_num_fields=10)
                values = {key: value[0] for key, value in fields.items()}
                save_report(db_path, values)
            except (ValueError, UnicodeError) as error:
                message = f'<p class="error" role="alert">{html.escape(str(error))}</p>'
                self.send_page(render_page(db_path, values.get("nickname", ""), message, values), 400)
                return
            except sqlite3.Error:
                self.send_page(b"Could not save this report. Please try again.", 500)
                return
            # Redirect after saving: browser refresh does not submit again.
            self.send_response(303)
            self.send_header("Location", "/?" + urlencode({"name": values["nickname"].strip(), "saved": "1"}))
            self.end_headers()
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", type=Path, default=Path(__file__).resolve().parent / "data" / "streetlight_demo.sqlite3")
    args = parser.parse_args()
    init_database(args.db)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.db))
    print(f"Open http://127.0.0.1:{server.server_port} in your browser.", flush=True)
    print("Stop the demo with Ctrl+C. Reports are saved locally.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
#this is where we'll start the basic app
