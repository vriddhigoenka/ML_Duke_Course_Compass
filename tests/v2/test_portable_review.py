"""AI-generated regression tests for offline review packets. See ATTRIBUTION.md."""

from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.compass_v2 import portable_review


class PacketPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.select = None
        self.options = {}
        self.import_attributes = {}
        self.remote_assets = []
        self.inline_styles = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "select":
            self.select = attrs.get("id")
        if tag == "option" and self.select:
            self.options.setdefault(self.select, []).append(attrs.get("value"))
        if tag == "button" and attrs.get("id") == "import":
            self.import_attributes = attrs
        if tag == "style":
            self.inline_styles += 1
        if tag == "script" and attrs.get("src"):
            self.remote_assets.append(attrs["src"])
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.remote_assets.append(attrs.get("href"))

    def handle_endtag(self, tag):
        if tag == "select":
            self.select = None


class PortableReviewTests(unittest.TestCase):
    def test_offline_pages_lock_task_and_need_no_server_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.object(portable_review, "ROOT", root):
                portable_review.run()
            for task in ["relevance", "skills"]:
                page = PacketPage()
                page.feed(
                    (
                        root / "output/reviewer-packet" / f"{task}-test-review.html"
                    ).read_text()
                )
                self.assertEqual(page.options["task"], [task])
                self.assertEqual(len(page.options["split"]), 1)
                self.assertIn("hidden", page.import_attributes)
                self.assertIn("disabled", page.import_attributes)
                self.assertEqual(page.remote_assets, [])
                self.assertGreater(page.inline_styles, 0)
