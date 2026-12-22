import copy
import json
import threading
import unittest
from http.client import HTTPConnection

from conformance.reference import call
from conformance.runner import CASES, command, execute, suite
from conformance.server import serve
from playground.__main__ import start


class Runner(unittest.TestCase):
    def test_all(self):
        self.assertEqual(len(suite()), 256)

    def test_negative_controls(self):
        key = "v1.auth.test"

        def double(cmd):
            call(cmd)
            return call(cmd)

        def altered(cmd):
            result = call(cmd)
            result["body"]["data"]["authenticated"] = False
            return result

        with serve() as (http, origin):
            for bad in [double, altered, lambda c: {}]:
                with self.assertRaises(AssertionError):
                    execute(http, origin, bad, dict(id=key))
            for account, status in [("limited", 403), ("direct", 200)]:
                execute(http, origin, call, dict(id=key, asKey=account, status=status))
            cmd = command(key, CASES[key], origin)
            cmd["credentials"]["environment"] = "production"
            self.assertEqual(call(cmd)["status"], 401)
            key = "v1.fulfillment-requests.store"
            arg = copy.deepcopy(CASES[key])
            arg["headers"].clear()
            self.assertEqual(call(command(key, arg, origin))["status"], 422)

    def test_browser_protocol(self):
        with start(0, "reference") as http:
            thread = threading.Thread(
                target=http.serve_forever, args=(0.01,), daemon=True
            )
            thread.start()
            self.addCleanup(http.shutdown)
            cookie = ""

            def fetch(path, data=None, origin=None):
                nonlocal cookie
                conn = HTTPConnection("127.0.0.1", http.server_port, timeout=4)
                conn.request(
                    "POST" if data is not None else "GET",
                    path,
                    data,
                    {"Origin": origin or http.origin, "Cookie": cookie},
                )
                res = conn.getresponse()
                body = res.read()
                if res.getheader("Set-Cookie"):
                    cookie = res.getheader("Set-Cookie").split(";")[0]
                conn.close()
                return res.status, res.getheader("Location"), body

            try:
                self.assertEqual(fetch("/run", "{}", "https://other.example")[0], 403)
                self.assertIn(b"Uniscript Sender", fetch("/docs")[2])
                self.assertNotIn(b"fixture-secret", fetch("/manifest")[2])
                for answer in ["no", "yes"]:
                    loc = fetch("/start")[1]
                    self.assertTrue(cookie.startswith(f"sender_lab_{http.server_port}="))
                    cookie = "sender_lab_0=other; " + cookie
                    self.assertEqual(fetch(loc)[0], 200)
                    self.assertEqual(fetch("/callback?state=bad")[0], 400)
                    callback = fetch("/decision", "approve=" + answer)[1]
                    self.assertEqual(fetch(callback)[0], 303)
                    self.assertEqual(fetch(callback)[0], 400)
                    self.assertEqual(
                        json.loads(fetch("/manifest")[2])["connected"], answer == "yes"
                    )
                self.assertEqual(fetch("/run", '{"disconnect":true}')[0], 200)
                self.assertFalse(json.loads(fetch("/manifest")[2])["connected"])
            finally:
                http.shutdown()
                thread.join()
