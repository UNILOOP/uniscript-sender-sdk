import unittest
from unittest.mock import patch

from conformance import local_oauth
from conformance.common import challenge
from conformance.reference import call
from conformance.server import serve


class OAuthIntegration(unittest.TestCase):
    def test_callback_exercise(self):
        app = {"client_id": "fixture-app", "client_secret": "fixture-secret"}
        verifier = "v" * 48
        for reuse in (False, True):
            with self.subTest(reuse=reuse), serve() as (server, origin):
                server.state.codes["once"] = (challenge(verifier), local_oauth.CALLBACK)
                server.state.scopes = ["auth:test", "pharmacies:read"]
                with patch.object(local_oauth, "ORIGIN", origin):
                    result = local_oauth.exercise(call, app, "once", verifier, reuse)
                expected = "Passed code reuse" if reuse else "Passed revocation"
                self.assertEqual(result, expected)
                self.assertEqual(server.state.calls[-1][2], 401)
