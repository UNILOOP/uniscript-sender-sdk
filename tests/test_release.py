import unittest

from scripts.release import version


class ReleaseTest(unittest.TestCase):
    def test_stable_tag(self):
        self.assertEqual(version("v0.12.3"), "0.12.3")
        self.assertEqual(version("v2.0.0"), "2.0.0")

    def test_invalid_tags(self):
        for tag in ("", "main", "1.2.3", "v1.0", "v01.2.3", "v1.2.3-rc1", "v1.2.3/../", "v1.2.3\n"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                version(tag)
