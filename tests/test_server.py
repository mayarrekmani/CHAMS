"""End-to-end check of the demo API over HTTP."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from chams.server import Handler
from tests.helpers import DR_CHEN, PATIENT_A, PATIENT_B, DbTest


class ServerTest(DbTest):
    def setUp(self):
        super().setUp()
        Handler.db = self.db
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        super().tearDown()

    def call(self, path, user_id, body=None):
        req = urllib.request.Request(self.base + path, headers={"X-User-Id": str(user_id), "Content-Type": "application/json"},
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read())

    def test_page_and_api_flow(self):
        with urllib.request.urlopen(self.base + "/") as r:
            self.assertIn(b"CHAMS", r.read())
        status, slots = self.call(f"/api/slots?date={self.day}&professional_id={DR_CHEN}", PATIENT_A)
        self.assertEqual(status, 200)
        pick = slots[0]
        body = {"professional_id": pick["professional_id"], "clinic_id": pick["clinic_id"], "slot": pick["slot"]}
        self.assertEqual(self.call("/api/book", PATIENT_A, body)[0], 200)
        self.assertEqual(self.call("/api/book", PATIENT_B, body)[0], 409)  # slot taken

    def test_roles_are_enforced_over_http(self):
        self.assertEqual(self.call(f"/api/schedule?start={self.day}", PATIENT_A)[0], 403)
        self.assertEqual(self.call("/api/my-appointments", 999)[0], 403)
