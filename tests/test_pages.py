import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from docgen import EXT


class PagesTest(unittest.TestCase):
    def test_project_root_and_language_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(
                [sys.executable, "-m", "docgen", "--sdk", "all", "--output", directory],
                check=True, stdout=subprocess.DEVNULL,
            )
            guides = {root / lang / "index.html" for lang in ["reference", *EXT]}
            for page in guides | {root / "index.html"}:
                with self.subTest(page=page.relative_to(root)):
                    html = page.read_text()
                    options = re.findall(r'<option value="([^"]+)"', html)
                    self.assertEqual({(page.parent / url).resolve() for url in options}, guides)
                    for anchor in ("setup", "oauth.authorize", "v1.orders.store"):
                        self.assertIn(f'<article id="{anchor}"', html)
