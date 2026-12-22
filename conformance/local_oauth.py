"""Interactive integration test for an isolated Uniscript development server."""

import argparse
import os
import secrets
import time
import uuid
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

from .common import challenge
from .runner import LANGUAGES, Driver, command

ORIGIN = "http://127.0.0.1:8000"
CALLBACK = "http://localhost:8899/callback"


def exercise(driver, app, code, verifier, reuse):
    def call(key, credentials, body=None):
        args = {"path": {}, "query": {}, "headers": {}}
        if body is not None:
            args["body"] = body
        request = command(key, args, ORIGIN)
        request["credentials"] = credentials
        return driver(request)

    payload = {
        "grant_type": "authorization_code",
        "code": code,
        "code_verifier": verifier,
        "redirect_uri": CALLBACK,
    }
    exchange = call("oauth.token", app, payload)
    if exchange.get("status") != 200:
        return "Exchange failed"
    grant = exchange["body"]
    if (
        grant.get("environment") != "sandbox"
        or grant.get("token_type") != "uniscript_hmac"
    ):
        return "Unexpected grant"
    signed = {name: grant[name] for name in ("key_identifier", "secret", "environment")}
    revoke = {"connection_id": grant["connection_id"]}
    disconnected = False
    try:
        for key in ("v1.auth.test", "v1.pharmacies.index"):
            if call(key, signed).get("status") != 200:
                return "Signed request failed"
        if reuse:
            repeated = call("oauth.token", app, payload)
            if (
                repeated.get("status") != 400
                or repeated["body"].get("error") != "invalid_grant"
            ):
                return "Unexpected code reuse response"
        elif call("oauth.revoke", app, revoke).get("status") != 200:
            return "Revocation failed"
        disconnected = call("v1.auth.test", signed).get("status") == 401
        if not disconnected:
            return "Grant still active"
        return "Passed code reuse" if reuse else "Passed revocation"
    finally:
        if not disconnected:
            call("oauth.revoke", app, revoke)


class Callback(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # The callback URL carries the authorization code.
        pass

    def reply(self, message, status=200, *, redirect=None, cookie=None):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
        )
        if redirect:
            self.send_header("Location", redirect)
        if cookie:
            self.send_header(
                "Set-Cookie",
                f"sdk_test={cookie}; HttpOnly; SameSite=Lax; Max-Age=300; Path=/callback",
            )
        self.end_headers()
        if not redirect:
            links = " ".join(f'<a href="/{lang}">{lang}</a>' for lang in LANGUAGES)
            self.wfile.write(f"<h1>{message}</h1><p>{links}</p>".encode())

    def do_GET(self):
        if self.headers.get("Host") != "localhost:8899":
            return self.reply("Invalid host", 403)
        url = urlsplit(self.path)
        app = self.server.credentials
        sdk = url.path[1:]
        if url.path == "/":
            return self.reply("Select an SDK for a disposable sandbox installation")
        if sdk in LANGUAGES:
            state, verifier, cookie = (secrets.token_urlsafe(48) for _ in range(3))
            self.server.pending = (sdk, state, verifier, cookie, time.monotonic() + 300)
            query = urlencode(
                {
                    "client_id": app["client_id"],
                    "response_type": "code",
                    "redirect_uri": CALLBACK,
                    "scope": "auth:test pharmacies:read",
                    "state": state,
                    "code_challenge_method": "S256",
                    "code_challenge": challenge(verifier),
                    "installation_id": str(uuid.uuid4()),
                    "medication_mode": "standard",
                    "environment": "sandbox",
                }
            )
            return self.reply(
                "", 302, redirect=ORIGIN + "/oauth/authorize?" + query, cookie=cookie
            )
        if url.path != "/callback" or not self.server.pending:
            return self.reply("No pending authorization", 400)
        sdk, state, verifier, cookie, deadline = self.server.pending
        query = parse_qs(url.query, keep_blank_values=True)
        binding = SimpleCookie(self.headers.get("Cookie", "")).get("sdk_test")
        if (
            time.monotonic() >= deadline
            or not binding
            or binding.value != cookie
            or query.get("state") != [state]
        ):
            return self.reply("Invalid or expired callback", 400)
        self.server.pending = None
        if "error" in query:
            return self.reply(
                "Denied"
                if query["error"] == ["access_denied"]
                else "Authorization failed"
            )
        if len(query.get("code", [])) != 1 or not query["code"][0]:
            return self.reply("Missing code", 400)
        try:
            with Driver(sdk) as driver:
                result = exercise(
                    driver, app, query["code"][0], verifier, self.server.reuse
                )
        except (KeyError, ValueError, OSError, TypeError):
            return self.reply("Driver failed. Check the local sandbox connection.", 502)
        self.reply(f"{sdk} · {result}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reuse", action="store_true", help="Test code reuse on a new disposable grant"
    )
    args = parser.parse_args()
    with HTTPServer(("127.0.0.1", 8899), Callback) as server:
        server.credentials = {
            "client_id": os.environ["UNISCRIPT_CLIENT_ID"],
            "client_secret": os.environ["UNISCRIPT_CLIENT_SECRET"],
        }
        server.reuse = args.reuse
        server.pending = None
        print("http://localhost:8899/", flush=True)
        server.serve_forever()
