"""Exercise the sample app's HTTP boundary with a real SDK driver on an ephemeral port."""

import json
import os
import threading
import unittest
from http.client import HTTPConnection

from conformance.runner import CASES, LANGUAGES
from docgen import NAMES
from playground.__main__ import start


class InstalledDriver(unittest.TestCase):
    def test_app_roundtrip(self):
        sdk = os.environ["SENDER_TEST_SDK"]
        self.assertIn(sdk, [*LANGUAGES, "reference"])
        with start(0, sdk) as app:
            thread = threading.Thread(
                target=app.serve_forever, args=(0.02,), daemon=True
            )
            thread.start()
            session = ""

            def request(path, data=None):
                nonlocal session
                conn = HTTPConnection("127.0.0.1", app.server_port, timeout=45)
                try:
                    conn.request(
                        "GET" if data is None else "POST",
                        path,
                        data,
                        {"Origin": app.origin, "Cookie": session},
                    )
                    res = conn.getresponse()
                    raw = res.read()
                    self.assertIn(res.status, [200, 303], path)
                    session = res.getheader("Set-Cookie", session).split(";")[0]
                    if res.status == 303:
                        return res.getheader("Location")
                    if res.getheader("Content-Type").startswith("application/json"):
                        return json.loads(raw)
                    return raw.decode()
                finally:
                    conn.close()

            def run(**args):
                value = request("/run", json.dumps(args))
                for secret in [
                    "fixture-installation",
                    "fixture-hook",
                    "fixture-direct",
                    "fixture-secret",
                ]:
                    self.assertNotIn(secret, json.dumps(value))
                return value

            try:
                self.assertEqual(request("/manifest")["sdk"], sdk)
                self.assertIn(NAMES[sdk] + " reference", request("/docs"))
                for answer in ["no", "yes"]:
                    consent = request("/start")
                    self.assertIn("Approve access", request(consent))
                    redirect = request("/decision", "approve=" + answer)
                    self.assertEqual(
                        request(redirect), "/" if answer == "yes" else "/?denied=1"
                    )
                    self.assertEqual(request("/manifest")["connected"], answer == "yes")
                self.assertTrue(run(disconnect=True)["revoked"])
                self.assertFalse(request("/manifest")["connected"])
                for key in [
                    "v1.auth.test",
                    "v1.orders.store",
                    "v1.webhook-endpoints.store",
                    "v1.fulfillment-requests.evidence",
                ]:
                    with self.subTest(key=key):
                        result = run(id=key, input=CASES[key])
                        self.assertIn(result["status"], [200, 201, 202])
                self.assertEqual(run(event="webhook.test")["result"]["checks"], 3)
                self.assertTrue(run(flow=4)[-1]["body"]["data"]["order_uuid"])
            finally:
                app.shutdown()
                thread.join()
