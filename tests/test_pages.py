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
                check=True,
                stdout=subprocess.DEVNULL,
            )
            guides = {root / lang / "index.html" for lang in ["reference", *EXT]}
            for page in guides | {root / "index.html"}:
                with self.subTest(page=page.relative_to(root)):
                    html = page.read_text()
                    options = re.findall(r'<option value="([^"]+)"', html)
                    self.assertEqual(
                        {(page.parent / url).resolve() for url in options}, guides
                    )
                    for anchor in ("setup", "oauth.authorize", "v1.orders.store"):
                        self.assertIn(f'<article id="{anchor}"', html)

    def test_hosted_language_links(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(
                [sys.executable, "-m", "docgen", "--sdk", "all", "--hosted",
                 "--output", directory],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            root = Path(directory)
            guides = {root / lang for lang in ["reference", *EXT]}
            for folder in guides | {root}:
                html = (folder / "index.html").read_text()
                options = re.findall(r'<option value="([^"]+)"', html)
                tabs = re.findall(r'<a href="([^"#]+)#setup"', html)
                for links in (options, tabs):
                    self.assertEqual({(folder / link).resolve() for link in links}, guides)
                    self.assertTrue(all(link.endswith("/") for link in links))

    def test_workflow_links_and_method_examples(self):
        from docgen import (
            FLOWS,
            OPS,
            ROOT,
            STEPS,
            QUICK,
            build,
            fragment,
            method,
            snippets,
        )

        self.assertEqual(set(STEPS), {f["id"][5:] for f in FLOWS})
        for lang in EXT:
            with self.subTest(lang=lang):
                examples = snippets(ROOT / "sdks" / lang / "examples", lang)
                methods = {key: method(examples[key][1]) for key in OPS}
                self.assertEqual(len(set(methods.values())), len(OPS))
                self.assertIn(methods["v1.auth.test"], QUICK[lang])
                html, md = build(lang)
                ids = set(re.findall(r' id="([^"]+)"', html))
                self.assertFalse(
                    set(re.findall(r'<a [^>]*href="#([^"]+)"', html)) - ids
                )
                articles = dict(
                    re.findall(r'<article id="([^"]+)">(.*?)</article>', html, re.S)
                )
                for key, call in methods.items():
                    page = articles[key]
                    self.assertIn(f'id="{fragment(call)}"', page)
                    self.assertIn("<h2>Returns</h2>", page)
                    self.assertLess(
                        page.index("Example response"), page.index("HTTP details")
                    )
                    self.assertIn(f"**Method** `{call}`", md)
                for flow, steps in STEPS.items():
                    page = articles["flow." + flow]
                    self.assertIn("data-lang=" + '"' + lang + '"', page)
                    self.assertIn('data-lang="json"', page)
                    for key, _, _ in steps:
                        target = fragment(methods[key]) if key in methods else key
                        self.assertIn(f'href="#{target}"', page)
