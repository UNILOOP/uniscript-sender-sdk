"""Local synthetic playground. Never forwards browser-supplied origins or credentials."""

import argparse
import base64
import copy
import hashlib
import json
import secrets
import time
from http.cookies import SimpleCookie
from http.server import ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

from conformance.common import OPS, ROOT, SPEC, challenge, validate
from conformance.fixture import Fixture
from conformance.runner import (
    CASES,
    FLOWS,
    LANGUAGES,
    Driver,
    command,
    event_check,
    execute,
    suite,
)
from conformance.server import Handler, serve


def redact(data):
    if isinstance(data, dict):
        return {
            k: "[redacted]"
            if k
            in [
                "secret",
                "one_time_secret",
                "code_verifier",
                "client_secret",
                "code_challenge",
            ]
            else redact(v)
            for k, v in data.items()
        }
    if isinstance(data, list):
        return list(map(redact, data))
    return data


class UI(Handler):
    def redirect(self, path, cookie=None):
        self.send_response(303)
        self.send_header("Location", path)
        if cookie:
            self.send_header(
                "Set-Cookie",
                f"{self.server.cookie_name}={cookie}; Path=/; HttpOnly; SameSite=Lax",
            )
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def session(self):
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        name = self.server.cookie_name
        sid = cookies[name].value if name in cookies else ""
        return self.server.sessions.get(sid)

    def do_GET(self):
        url = urlsplit(self.path)
        if self.headers.get("Host") != self.server.host:
            return self.send(403, {})
        session = self.session()
        if url.path == "/start":
            sid = secrets.token_urlsafe(24)
            verifier = secrets.token_urlsafe(48)
            params = dict(
                response_type="code",
                client_id="fixture-app",
                state=secrets.token_urlsafe(24),
                scope="auth:test pharmacies:read webhooks:manage",
                code_challenge_method="S256",
                code_challenge=challenge(verifier),
                environment="sandbox",
                redirect_uri=self.server.origin + "/callback",
            )
            self.server.sessions[sid] = dict(
                params=params, verifier=verifier, expires=time.time() + 300
            )
            return self.redirect("/oauth/authorize?" + urlencode(params), sid)
        if url.path == "/oauth/authorize":
            if (
                not session
                or session.get("params")
                != {k: v[0] for k, v in parse_qs(url.query).items()}
                or time.time() > session["expires"]
            ):
                return self.send(400, {"error": "expired_request"})
            validate(
                SPEC["components"]["schemas"]["SenderAuthorization"], session["params"]
            )
            return self.asset("consent.html")
        if url.path == "/callback":
            query = parse_qs(url.query)
            if (
                not session
                or "params" not in session
                or query.get("state") != [session["params"]["state"]]
                or time.time() > session["expires"]
            ):
                return self.send(400, {"error": "invalid_state"})
            params = session.pop("params")
            verifier = session.pop("verifier")
            if "error" in query:
                return self.redirect("/?denied=1")
            with serve() as (http, origin), Driver(self.server.sdk) as driver:
                http.state = session["fixture"]
                arg = copy.deepcopy(CASES["oauth.token"])
                arg["body"].update(
                    code=query.get("code", [""])[0],
                    redirect_uri=params["redirect_uri"],
                    code_verifier=verifier,
                )
                grant = driver(command("oauth.token", arg, origin))
                if grant["status"] != 200:
                    return self.send(400, {"error": "invalid_grant"})
                auth = command(
                    "v1.auth.test", CASES["v1.auth.test"], origin, "installation"
                )
                auth["credentials"] = {
                    key: grant["body"][key] for key in auth["credentials"]
                }
                session["connected"] = driver(auth)["status"] == 200
            return self.redirect("/")
        if url.path == "/docs" or url.path.startswith("/docs/"):
            lang = self.server.sdk if url.path == "/docs" else url.path[6:]
            if lang not in self.server.languages:
                return self.send(404, {})
            if lang not in self.server.docs:
                from docgen import build

                self.server.docs[lang] = build(lang, languages=self.server.languages)[
                    0
                ].encode()
            raw = self.server.docs[lang]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header(
                "Content-Security-Policy",
                f"default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{self.server.script_digest}'; frame-ancestors 'none'",
            )
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            return self.wfile.write(raw)
        if url.path == "/manifest":
            return self.send(
                200,
                dict(
                    operations=OPS,
                    titles={
                        k: SPEC["paths"][v["path"]][v["method"].lower()]["summary"]
                        for k, v in OPS.items()
                    },
                    cases=redact(CASES),
                    flows=FLOWS,
                    events=list(SPEC["webhooks"]),
                    sdk=self.server.sdk,
                    connected=bool(session and session.get("connected")),
                ),
            )
        if url.path in ["/", "/app.js", "/style.css"]:
            return self.asset(url.path[1:] or "index.html")
        self.send(404, {})

    def asset(self, name):
        raw = (ROOT / "playground" / name).read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type",
            {"html": "text/html", "css": "text/css", "js": "text/javascript"}[
                name.split(".")[-1]
            ]
            + "; charset=utf-8",
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; form-action 'self'",
        )
        self.send_header("Referrer-Policy", "strict-origin")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if (
            self.headers.get("Origin") != self.server.origin
            or self.headers.get("Host") != self.server.host
        ):
            return self.send(403, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 131072:
                return self.send(413, {})
            raw = self.rfile.read(length)
            session = self.session()
            if self.path == "/decision":
                if not session or "params" not in session or session.get("decided"):
                    return self.send(400, {})
                session["decided"] = True
                p = session["params"]
                out = dict(state=p["state"])
                if parse_qs(raw.decode()).get("approve") == ["yes"]:
                    code = secrets.token_urlsafe(24)
                    session["fixture"] = Fixture()
                    session["fixture"].codes = {
                        code: (p["code_challenge"], p["redirect_uri"])
                    }
                    session["fixture"].scopes = p["scope"].split()
                    out.update(code=code)
                else:
                    out.update(error="access_denied")
                return self.redirect("/callback?" + urlencode(out))
            if self.path != "/run":
                return self.send(404, {})
            data = json.loads(raw)
            sdk = self.server.sdk
            if "suite" in data:
                return self.send(200, suite(sdk))
            with serve() as (http, origin), Driver(sdk) as driver:
                if "disconnect" in data:
                    http.state = session["fixture"]
                    execute(http, origin, driver, {"id": "oauth.revoke"})
                    session.clear()
                    return self.send(200, {"revoked": True})
                if "event" in data:
                    event = data["event"]
                    return self.send(
                        200,
                        dict(
                            result=event_check(driver, event),
                            example=SPEC["webhooks"][event]["post"]["requestBody"][
                                "content"
                            ]["application/json"]["example"],
                        ),
                    )
                if "flow" in data:
                    steps = FLOWS[data["flow"]]["steps"]
                    results = []
                    for step in steps:
                        res = execute(http, origin, driver, step)
                        results.append(
                            dict(id=step.get("id", "Patient selected"), **res)
                        )
                    return self.send(200, redact(results))
                key = data["id"]
                arg = data["input"]
                if data.get("account") not in (
                    None,
                    "",
                    "installation",
                    "direct",
                    "limited",
                    "uniemr",
                ) or set(arg["headers"]) - {"Idempotency-Key"}:
                    return self.send(
                        400,
                        {
                            "error": "Use a fixture credential and supported request headers."
                        },
                    )
                if key == "oauth.token":
                    arg["body"]["code_verifier"] = CASES[key]["body"]["code_verifier"]
                if arg["path"] != CASES[key]["path"] and any(
                    not isinstance(v, str) or not v.replace("-", "").isalnum()
                    for v in arg["path"].values()
                ):
                    return self.send(400, {"error": "Invalid path value"})
                result = driver(command(key, arg, origin, data.get("account")))
                return self.send(200, redact(result))
        except Exception as exc:
            self.send(
                400,
                {
                    "error": str(exc)[:160]
                    if isinstance(exc, AssertionError)
                    else "Check input and driver configuration",
                    "kind": type(exc).__name__,
                },
            )

    def do_DELETE(self):
        self.send(405, {})

    do_PATCH = do_PUT = do_DELETE


def start(port, sdk):
    http = ThreadingHTTPServer(("127.0.0.1", port), UI)
    http.host = "127.0.0.1:" + str(http.server_port)
    http.origin = "http://" + http.host
    from docgen import build

    http.languages = {
        k: "/docs/" + k
        for k in ["reference", *LANGUAGES]
        if k == "reference" or (ROOT / "sdks" / k / "driver").exists()
    }
    http.docs = {sdk: build(sdk, languages=http.languages)[0].encode()}
    script = (ROOT / "docgen/navigation.js").read_text().encode()
    http.script_digest = base64.b64encode(hashlib.sha256(script).digest()).decode()
    http.sdk = sdk
    # Browser cookies are shared across ports on the same host.
    http.cookie_name = f"sender_lab_{http.server_port}"
    http.sessions = {}
    return http


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8731)
    parser.add_argument("--sdk", choices=["reference"] + LANGUAGES, default="reference")
    args = parser.parse_args()
    with start(args.port, args.sdk) as http:
        print(http.origin, flush=True)
        http.serve_forever()
