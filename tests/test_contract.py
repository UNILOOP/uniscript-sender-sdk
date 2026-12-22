import json
import re
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from conformance.common import (
    OPS,
    SPEC,
    canonical,
    challenge,
    load,
    signature,
    validate,
    verify_webhook,
    webhook_headers,
)
from conformance.runner import CASES, FLOWS, LANGUAGES
from docgen import EXT, FEATURES, build, snippets


class Contract(unittest.TestCase):
    def test_hosted_environments(self):
        hosts = ["https://dev.uniscript.com", "https://app.uniscript.com"]
        self.assertEqual([server["url"] for server in SPEC["servers"]], hosts)
        for lang in ("reference", *LANGUAGES):
            with self.subTest(lang=lang):
                html, md = build(lang)
                self.assertIn("Uniscript administrator", html)
                self.assertIn("UNISCRIPT_CLIENT_SECRET", md)
                for host in hosts:
                    self.assertIn(host, html)
                    self.assertIn(host, md)
                if lang != "reference":
                    self.assertIn("curl -fsSLO", md)
                    self.assertNotIn("gh auth login", md)

    def test_inventory(self):
        self.assertEqual(set(CASES), set(OPS))
        self.assertEqual(len(OPS), 73)
        self.assertEqual(
            Counter(m["access"] for m in OPS.values()),
            dict(public=1, app=2, installation=14, uniemr=1, signed=55),
        )
        names = []
        for path, methods in SPEC["paths"].items():
            for method, op in methods.items():
                key = op["operationId"]
                names.append(key)
                self.assertEqual(OPS[key], op["x-sender"])
                self.assertEqual(
                    (OPS[key]["method"], OPS[key]["path"]), (method.upper(), path)
                )
                self.assertEqual(
                    set(re.findall(r"{(\w+)}", path)),
                    {p["name"] for p in op["parameters"] if p["in"] == "path"},
                )
                self.assertEqual(
                    set(CASES[key]["path"]), set(re.findall(r"{(\w+)}", path))
                )
                if "requestBody" in op:
                    schema = op["requestBody"]["content"]["application/json"]["schema"]
                    Draft202012Validator.check_schema(schema)
                    validate(schema, CASES[key]["body"])
                self.assertTrue(op["summary"])
        self.assertCountEqual(names, list(OPS))
        for model in SPEC["components"]["schemas"].values():
            Draft202012Validator.check_schema(model)
        for ref in re.findall(r'"\$ref": "([^"]+)"', json.dumps(SPEC)):
            self.assertTrue(ref.startswith("#/components/schemas/"))
            self.assertIn(ref.split("/")[-1], SPEC["components"]["schemas"])
        self.assertEqual(
            {step["id"] for f in FLOWS for step in f["steps"] if "id" in step}, set(OPS)
        )
        for flow in FLOWS:
            for step in flow["steps"]:
                if "id" in step:
                    self.assertIn(step["id"], OPS)

    def test_order_inputs(self):
        from conformance.common import operation
        from jsonschema import ValidationError

        def body(key):
            return operation(key)["requestBody"]["content"]["application/json"][
                "schema"
            ]

        self.assertNotIn("cda_repository", body("v1.orders.store")["properties"])
        self.assertNotIn("secret", body("v1.orders.cancel")["properties"])
        with self.assertRaises(ValidationError):
            validate(body("v1.orders.reroute"), {"expected_route_version": 1})

    def test_webhook_catalog(self):
        self.assertEqual(len(SPEC["webhooks"]), 97)
        for key, event in SPEC["webhooks"].items():
            media = event["post"]["requestBody"]["content"]["application/json"]
            validate(media["schema"], media["example"])
            self.assertEqual(media["example"]["event_type"], key)

    def test_vectors(self):
        for v in load("conformance/vectors.json"):
            self.assertEqual(canonical(v["query"]), v["canonical"])
            self.assertEqual(
                signature(
                    v["secret"],
                    v["method"],
                    v["path"],
                    v["query"],
                    v["body"].encode(),
                    v["stamp"],
                    v["nonce"],
                    v["env"],
                ),
                v["signature"],
            )
        self.assertEqual(
            challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"),
            "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
        )

    def test_receiver(self):
        seen = set()
        headers = webhook_headers(b"{}", "abc", "demo", 600)
        for body, stamp in [(b"{} ", 600), (b"{}", 901), (b"{}", 299)]:
            self.assertFalse(verify_webhook(body, headers, "demo", seen, stamp))
        self.assertTrue(verify_webhook(b"{}", headers, "demo", seen, 600))
        self.assertFalse(verify_webhook(b"{}", headers, "demo", seen, 600))

    def test_docs(self):
        html, md = build()
        for key in FEATURES | {"event." + k for k in SPEC["webhooks"]}:
            self.assertIn(f'id="{key}"', html)
            self.assertIn(key, md)
        for key in OPS:
            self.assertIn(f'href="#{key}"', html)
        self.assertEqual(html.count("Example response"), len(OPS))
        for secret in ("fixture-hook", "fixture-installation"):
            self.assertNotIn(secret, html)
            self.assertNotIn(secret, md)
        self.assertEqual(set(EXT), set(LANGUAGES))
        with tempfile.TemporaryDirectory() as tmp:
            for lang, ext in EXT.items():
                folder = Path(tmp) / "sdks" / lang / "examples"
                folder.mkdir(parents=True)
                comment = "#" if lang in ("ruby", "python") else "//"
                with self.assertRaisesRegex(ValueError, "missing"):
                    snippets(folder, lang)
                source = folder / ("demo." + ext)
                marker = lambda key: (
                    f"{comment} @uniscript {key} | Example\nclient.call()\n{comment} @uniscript end\n"
                )
                source.write_text("".join(marker(k) for k in sorted(FEATURES)))
                languages = {key: f"../{key}/index.html" for key in ["reference", *EXT]}
                html, md = build(lang, Path(tmp), languages)
                for key, path in languages.items():
                    selected = " selected" if key == lang else ""
                    self.assertIn(f'<option value="{path}"{selected}>', html)
                pages = re.findall(r'<article id="([^"]+)"', html)
                self.assertCountEqual(
                    pages,
                    FEATURES
                    | {"methods", "workflows"}
                    | {"event." + k for k in SPEC["webhooks"]}
                    | {"model." + k for k in SPEC["components"]["schemas"]},
                )
                self.assertFalse(
                    set(re.findall(r'<a [^>]*href="#([^"]+)"', html)) - set(pages)
                )
                self.assertEqual(html.count("client.call()"), len(FEATURES))
                self.assertEqual(md.count("client.call()"), len(FEATURES))
                source.write_text(marker("setup") * 2)
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    snippets(folder, lang)
