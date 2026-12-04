"""Demo web server: python -m chams.server, then open http://localhost:8000"""
import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import availability, booking, cancellation, reception
from .db import Forbidden, Rejected, seed, tx, user

DB = os.environ.get("CHAMS_DB", "chams-demo.db")
PAGE = Path(__file__).resolve().parent.parent / "static" / "index.html"


def get_routes(db, me, q):
    return {
        "/api/slots": lambda: booking.free_slots(db, q["date"], q.get("clinic_id"), q.get("professional_id"), q.get("service")),
        "/api/my-appointments": lambda: booking.my_appointments(db, me),
        "/api/my-hours": lambda: availability.my_hours(db, me),
        "/api/schedule": lambda: reception.schedule(db, me, q["start"]),
        "/api/patients": lambda: reception.patients(db, me),
    }


def post_routes(db, me, b):
    return {
        "/api/book": lambda: {"appointment_id": booking.book(db, me, b["professional_id"], b["clinic_id"], b["slot"], b.get("patient_id"))},
        "/api/cancel": lambda: cancellation.cancel(db, me, b["appointment_id"]),
        "/api/reschedule": lambda: cancellation.reschedule(db, me, b["appointment_id"], b["slot"]),
        "/api/hours": lambda: {"id": availability.set_hours(db, me, b["clinic_id"], b["weekday"], b["start"], b["end"])},
        "/api/time-off": lambda: {"id": availability.block_time(db, me, b["start"], b["end"])},
    }


class Handler(BaseHTTPRequestHandler):
    db = DB

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _handle(self, routes_for, payload):
        path = urlparse(self.path).path
        try:
            if path == "/api/users":  # public list of demo identities for the role picker
                with tx(self.db) as con:
                    return self._send(200, [dict(r) for r in con.execute(
                        "SELECT u.id, u.name, u.role, u.clinic_id, c.name AS clinic FROM users u LEFT JOIN clinics c ON c.id = u.clinic_id")])
            # shortcut: demo identity comes from a header, not a login; real auth (Sprint 0 SSO) replaces this.
            me = user(self.db, int(self.headers.get("X-User-Id", "0")))
            route = routes_for(self.db, me, payload).get(path)
            if route is None:
                return self._send(404, {"error": "not found"})
            self._send(200, route())
        except Forbidden as e:
            self._send(403, {"error": str(e)})
        except Rejected as e:
            self._send(409, {"error": str(e)})
        except (KeyError, ValueError, TypeError, sqlite3.IntegrityError) as e:
            self._send(400, {"error": f"bad request: {e}"})

    def do_GET(self):
        if urlparse(self.path).path in ("/", "/index.html"):
            return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        self._handle(get_routes, q)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "body must be JSON"})
        self._handle(post_routes, body)

    def log_message(self, *args):  # keep request logs free of patient details
        pass


def main():
    seed(DB)
    port = int(os.environ.get("PORT", 8000))
    print(f"CHAMS demo running at http://localhost:{port}  (database: {DB})")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
