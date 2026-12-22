import argparse
import base64
import copy
import json
import select
import subprocess
import sys

from .common import OPS, ROOT, SPEC, load, operation, validate, webhook_headers
from .fixture import Fixture
from .server import serve

CASES = load("conformance/cases.json")
FLOWS = load("contract/workflows.json")
LANGUAGES = ["ruby", "python", "go", "java", "node", "php", "dotnet"]


def driver_path(sdk):
    if sdk == "reference":
        return [sys.executable, "-m", "conformance.reference"]
    if sdk not in LANGUAGES:
        raise ValueError("unknown driver")
    return [str(ROOT / "sdks" / sdk / "driver")]


def command(key, arg, origin, account=None):
    m = OPS[key]
    access = m["access"]
    account = account or (access if access in ["installation", "uniemr"] else "direct")
    credentials = {
        "key_identifier": account,
        "secret": "fixture-" + account,
        "environment": "sandbox",
    }
    if access == "app":
        credentials = {"client_id": "fixture-app", "client_secret": "fixture-secret"}
    if access == "public":
        credentials = {}
    return dict(id=key, origin=origin, operation=m, credentials=credentials, input=arg)


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def execute(server, origin, call, step):
    if step.get("action") == "select":
        check(server.state.invitations == 1, "duplicate invitation")
        server.state.select()
        return {"status": 200, "body": {"selected": True}}
    key = step["id"]
    arg = copy.deepcopy(CASES[key])
    for part in ["headers", "query", "path", "body"]:
        if part in step:
            arg.setdefault(part, {}).update(step[part])
    for k in step.get("remove", []):
        arg["body"].pop(k, None)
    cmd = command(key, arg, origin, step.get("asKey"))
    expected = step.get("status", OPS[key]["statuses"][0])
    if step.get("negative"):
        if cmd["operation"]["access"] == "app":
            cmd["credentials"]["client_secret"] = "wrong"
        elif cmd["operation"]["access"] == "public":
            arg["body"].pop("admin_email")
        else:
            cmd["credentials"]["secret"] = "wrong"
        expected = 422 if cmd["operation"]["access"] == "public" else 401
    before = len(server.state.calls)
    result = call(cmd)
    check(len(server.state.calls) == before + 1, key + " expected exactly one request")
    method, path, status, value, sent = server.state.calls[-1]
    check(
        (method, path)
        == (cmd["operation"]["method"], cmd["operation"]["path"].format(**arg["path"])),
        key + " route mismatch",
    )
    check(
        status == expected and result["status"] == expected,
        f"{key} expected {expected}, received {status}",
    )
    if isinstance(value, bytes):
        value = {"base64": base64.b64encode(value).decode()}
    else:
        response = operation(key)["responses"][
            str(status) if status < 300 else "default"
        ]
        validate(response["content"]["application/json"]["schema"], value)
    check(result["body"] == value, key + " response mismatch")
    if status < 300:
        body = sent["body"].copy()
        if key.startswith("oauth."):
            for k in ["client_id", "client_secret"]:
                body.pop(k, None)
        check(
            body == arg.get("body", {})
            and sent["query"] == arg["query"]
            and sent["headers"] == arg["headers"],
            key + " wire mismatch",
        )
    for dotted, expected_value in step.get("expect", {}).items():
        actual = result["body"]
        for part in dotted.split("."):
            actual = actual[int(part)] if isinstance(actual, list) else actual[part]
        check(actual == expected_value, key + " " + dotted)
    return result


class Driver:
    def __init__(self, sdk):
        self.sdk = sdk

    def __enter__(self):
        self.p = subprocess.Popen(
            driver_path(self.sdk),
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        return self

    def __call__(self, cmd):
        self.p.stdin.write(json.dumps(cmd) + "\n")
        self.p.stdin.flush()
        if not select.select([self.p.stdout], [], [], 10)[0]:
            raise TimeoutError(cmd["id"])
        return json.loads(self.p.stdout.readline())

    def __exit__(self, *exc):
        self.p.stdin.close()
        try:
            self.p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.p.stdout.close()


def event_check(driver, name):
    import time

    media = SPEC["webhooks"][name]["post"]["requestBody"]["content"]["application/json"]
    example = media["example"]
    validate(media["schema"], example)
    raw = json.dumps(example, ensure_ascii=False, separators=(",", ":"))
    secret = "fixture-hook"
    stamp = int(time.time())
    for offset, tail in [(0, ""), (0, " "), (-600, "")]:
        headers = webhook_headers(
            raw.encode(), example["event_id"], secret, stamp + offset
        )
        result = driver(
            dict(
                id="webhooks.verify",
                input=dict(raw=raw + tail, headers=headers),
                credentials={"secret": secret},
            )
        )
        check(
            result == {"valid": not offset and not tail}, name + " verification failed"
        )
    return {"id": name, "event": True, "checks": 3}


def suite(sdk="reference", only=None):
    results = []
    with serve() as (server, origin), Driver(sdk) as driver:
        for key in OPS:
            if only and only != key:
                continue
            for negative in [False, True]:
                server.state = Fixture()
                result = execute(
                    server, origin, driver, {"id": key, "negative": negative}
                )
                results.append(
                    {"id": key, "negative": negative, "status": result["status"]}
                )
        if not only:
            for name in SPEC["webhooks"]:
                results.append(event_check(driver, name))
            for flow in FLOWS:
                server.state = Fixture()
                for step in flow["steps"]:
                    execute(server, origin, driver, step)
                results.append({"id": flow["title"], "steps": len(flow["steps"])})
    check(results, "unknown operation")
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--sdk", choices=["reference"] + LANGUAGES, default="reference")
    cli.add_argument("--only", choices=OPS)
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    results = suite(args.sdk, args.only)
    print(
        json.dumps(results)
        if args.json
        else f"{args.sdk}: {len(results)} checks passed"
    )
