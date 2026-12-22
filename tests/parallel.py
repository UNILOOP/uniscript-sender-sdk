import os
import unittest
from concurrent.futures import ThreadPoolExecutor

from conformance.runner import LANGUAGES, suite


class Parallel(unittest.TestCase):
    def test_isolation(self):
        native = os.environ.get("SENDER_COMPARE_NATIVE") == "1"
        drivers = LANGUAGES if native else ["reference"] * len(LANGUAGES)
        expected = suite()
        self.assertEqual(len(expected), 256)
        with ThreadPoolExecutor(max_workers=len(drivers)) as pool:
            runs = [(sdk, pool.submit(suite, sdk)) for sdk in drivers]
            for sdk, run in runs:
                with self.subTest(sdk=sdk):
                    self.assertEqual(run.result(), expected)
