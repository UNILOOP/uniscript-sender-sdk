import os
import time
import unittest
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from conformance.common import challenge, load, uid, webhook_headers
from conformance.fixture import Fixture
from conformance.runner import CASES, command
from conformance.server import serve
from _dispatch import CALLS
from examples import guides, operations, workflows
from uniscript import (
    AuthenticationError, Client, ConflictError, ConsentError, RateLimitError,
    Response, UniscriptError, ValidationError, canonical_query, dose_terms, pages,
    quantity_terms, sign, verify_webhook,
)


class UnitTests(unittest.TestCase):
    def test_vectors(self):
        for v in load("conformance/vectors.json"):
            self.assertEqual(canonical_query(v["query"]), v["canonical"])
            self.assertEqual(sign(v["secret"], v["method"], v["path"], v["query"],
                                  v["body"].encode(), v["stamp"], v["nonce"], v["env"]),
                             v["signature"])
        self.assertEqual(guides.signing(), load("conformance/vectors.json")[0]["signature"])

    def test_delivery(self):
        raw = b'{"event_type":"future", "extra":1}'
        headers = webhook_headers(raw, uid(), "test", int(time.time()))
        event = guides.verify(raw, headers, "test")
        saved = []
        guides.route(event, {}, saved.append)
        self.assertEqual(saved[0]["extra"], 1)
        self.assertFalse(verify_webhook(raw + b" ", headers, "test"))
        self.assertFalse(verify_webhook(raw, headers, "test", now=time.time() + 301))
        self.assertFalse(verify_webhook(raw, {}, "test"))
        self.assertFalse(verify_webhook(raw, dict(headers, **{"Uniexchange-Signature": "ü"}), "test"))
        self.assertTrue(verify_webhook(raw, {k.lower(): v for k, v in headers.items()}, "test"))

    def test_guards(self):
        for url in ("http://remote.example.test", "https://test.invalid/api", "https://a:b@host"):
            with self.assertRaises(ValueError):
                Client(url)
        client = Client("https://test.invalid")
        with self.assertRaises(ValueError):
            client.orders.retrieve("..")
        with self.assertRaises(ValueError):
            client.auth.test()
        with self.assertRaises(ValueError):
            dose_terms(uid(), "once_daily", 30, dose_amount="1")
        self.assertEqual(dose_terms(uid(), "once_daily", 30, dose_variation_uuid=uid())
                         ["dose_variation_uuid"], uid())

    def test_pagination(self):
        seen = []

        def fetch(*, query):
            seen.append(query)
            meta = {"next_before": None if "before" in query else "next-id"}
            return Response(200, {"data": [], "meta": meta}, {})

        self.assertEqual(len(list(pages(fetch, query={"limit": 1}))), 2)
        self.assertEqual(seen[-1], {"limit": 1, "before": "next-id"})
        link = Response(200, {"links": {"next": "https://other.invalid/?page=3"}}, {})
        it = pages(lambda **kw: link)
        next(it)
        next(it)
        with self.assertRaises(UniscriptError):
            next(it)

    def test_retry_and_body(self):
        client = Client("https://test.invalid", key_identifier="key", secret="secret", read_retries=1)
        attempts = []

        def fail(method, target, raw, headers):
            attempts.append((headers["X-Uniscript-Nonce"], raw))
            return Response(429, {"code": "limit"}, {"retry-after": "0"})

        with patch.object(client._http, "_send", fail):
            with self.assertRaises(RateLimitError):
                client.orders.list()
            self.assertEqual(len(attempts), 2)
            self.assertNotEqual(attempts[0][0], attempts[1][0])
            with self.assertRaises(RateLimitError):
                client.auth.test(body=None)
            self.assertEqual(len(attempts), 3)
            self.assertEqual(attempts[-1][1], b"null")
            with self.assertRaises(RateLimitError):
                client.orders.create(body={"quantity": Decimal("12.012345678901234567")})
            self.assertEqual(attempts[-1][1], b'{"quantity":12.012345678901234567}')


class LocalTests(unittest.TestCase):
    def setUp(self):
        self.server, self.origin = self.enterContext(serve())
        self.client = Client(self.origin, key_identifier="direct", secret="fixture-direct")
        self.enterContext(patch.object(guides, "origin", self.origin))
        self.enterContext(patch.dict(os.environ, UNISCRIPT_KEY="direct", UNISCRIPT_SECRET="fixture-direct",
                                    UNISCRIPT_CLIENT_ID="fixture-app", UNISCRIPT_CLIENT_SECRET="fixture-secret"))

    def consent(self):
        app, pending, url = guides.authorize()
        params = parse_qs(urlsplit(url).query)
        self.assertEqual(params["code_challenge"], [challenge(pending.verifier)])
        self.assertNotIn(pending.verifier, url)
        code = pending.state[:12]
        self.server.state.codes[code] = (params["code_challenge"][0], pending.redirect_uri)
        return app, pending, {"state": pending.state, "code": code}

    def test_operation_examples(self):
        self.assertEqual(CALLS.keys(), CASES.keys())
        for key, (resource, name, _) in CALLS.items():
            with self.subTest(key=key):
                self.server.state = Fixture()
                spec = command(key, CASES[key], self.origin)
                client = Client(self.origin, **spec["credentials"])
                example = getattr(operations, resource + "_" + name)
                self.assertEqual(example(client).status, spec["operation"]["statuses"][0])
                self.assertEqual(len(self.server.state.calls), 1)

    def test_oauth_options(self):
        app = Client(self.origin, client_id="fixture-app", client_secret="fixture-secret")
        callback = "https://client.example.test/callback"
        options = dict(installation_id=uid(2), organization_hint=uid(1), medication_mode="otc_only")
        url = app.authorize(callback, ["auth:test"], **options).url
        params = parse_qs(urlsplit(url).query)
        for key, value in options.items():
            self.assertEqual(params[key], [value])
        with self.assertRaises(ValueError):
            app.authorize(callback, [])
        with self.assertRaises(ValueError):
            app.authorize(callback, ["auth:test"], medication_mode="unknown")

    def test_oauth(self):
        app, pending, query = self.consent()
        with self.assertRaises(ConsentError):
            app.exchange(pending, dict(query, state="invalid"))
        pending.expires_at = 0
        with self.assertRaises(ConsentError):
            app.exchange(pending, query)
        app, pending, query = self.consent()
        with self.assertRaises(ConsentError):
            app.exchange(pending, dict(query, error="access_denied"))
        self.assertFalse(self.server.state.calls)
        app, pending, query = self.consent()
        sender = workflows.connect(app, pending, query)
        with self.assertRaises(AuthenticationError):
            sender.auth.test()
        with self.assertRaises(ConsentError):
            app.exchange(pending, query)
        app, pending, query = self.consent()
        grant = guides.callback(app, pending, query)
        used = dict(code=query["code"], redirect_uri=pending.redirect_uri, code_verifier=pending.verifier,
                    grant_type="authorization_code")
        self.assertTrue(workflows.reuse(app, used, app.for_grant(grant)))

    def test_orders(self):
        payload = guides.order()
        submitted = workflows.submit(self.client, payload, "order-key")
        self.assertEqual(submitted.data["uuid"], uid())
        replay = self.client.orders.create(body=payload, idempotency_key="order-key")
        self.assertTrue(replay.meta["idempotency"]["replayed"])
        with self.assertRaises(ConflictError):
            self.client.orders.create(body=dict(payload, external_order_id="other"),
                                      idempotency_key="order-key")
        with self.assertRaises(ValidationError) as ctx:
            self.client.orders.create(body={})
        self.assertTrue(ctx.exception.errors)
        self.assertTrue(ctx.exception.request_id)
        self.assertEqual(guides.errors(Client(self.origin, key_identifier="direct", secret="bad"))[0], 401)

    def test_draft(self):
        payload = guides.order()
        invitation = workflows.patient_choice(self.client, payload, "draft-key")
        self.assertTrue(invitation["invitation_sent"])
        draft = self.client.order_drafts.retrieve(uid())
        with self.assertRaises(TimeoutError):
            self.client.track_order(draft, max_polls=1)
        self.server.state.select()
        self.assertEqual(guides.track(self.client, draft)["uuid"], uid())
        self.assertEqual(self.server.state.invitations, 1)

    def test_selection(self):
        client = guides.credentials()
        self.assertEqual(len(guides.pagination(client)), 2)
        self.assertEqual(guides.resolve(client, uid(), uid()), ([], ["24.5000", "19.9000"]))
        self.assertEqual(workflows.catalog(client, uid())[1]["total"], "19.9000")
        self.assertTrue(workflows.dose(client, uid())[1])
        result = client.order_selection.resolve_quantity(uid(), body=quantity_terms(Decimal("1.25"), "tablet"))
        self.assertEqual(result.data["requested_quantity"], "1.25")

    def test_other_flows(self):
        client = self.client
        self.assertTrue(workflows.direct(client, CASES["sender-registrations.store"]["body"]))
        self.assertTrue(workflows.discovery(client))
        self.assertTrue(workflows.documents(client, uid()))
        self.assertTrue(workflows.fulfillment(client, uid(), uid(), uid(), uid()).startswith(b"%PDF"))
        self.assertTrue(workflows.erx(client))
        secrets = {}
        installation = Client(self.origin, key_identifier="installation", secret="fixture-installation")
        self.assertTrue(workflows.webhooks(installation, secrets.__setitem__).data)
        self.assertIn(uid(), secrets)
        workflows.provision(Client(self.origin, key_identifier="uniemr", secret="fixture-uniemr"),
                            secrets.__setitem__)
        self.assertEqual(secrets[uid()], "fixture-hook")


class HostedTest(unittest.TestCase):
    def test_hosted_consent(self):
        for env, host in (("sandbox", "dev.uniscript.com"), ("production", "app.uniscript.com")):
            options = {} if env == "sandbox" else {"environment": env}
            app = Client(client_id="test", **options)
            url = urlsplit(app.authorize("https://client.example.test/callback", ["auth:test"]).url)
            self.assertEqual((url.scheme, url.hostname), ("https", host))
            self.assertEqual(parse_qs(url.query)["environment"], [env])
        with self.assertRaises(ValueError):
            Client("https://app.uniscript.com", environment="sandbox")
