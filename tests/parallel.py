import unittest
from concurrent.futures import ThreadPoolExecutor

from conformance.runner import LANGUAGES, suite


class Parallel(unittest.TestCase):
    def test_isolation(self):
        with ThreadPoolExecutor(max_workers=len(LANGUAGES)) as pool:
            reports = list(pool.map(lambda _: suite(), LANGUAGES))
        self.assertEqual(len(reports), 7)
        self.assertEqual(len(reports[0]), 256)
        for report in reports:
            self.assertEqual(report, reports[0])
