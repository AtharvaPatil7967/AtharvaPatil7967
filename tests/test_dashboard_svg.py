from datetime import datetime, timedelta, timezone
import re
from unittest import TestCase
from xml.etree import ElementTree as ET

from scripts.fetch_github_statistics import Portfolio, Snapshot
from scripts.generate_statistics_svg import OUTPUT, images

NS = "{http://www.w3.org/2000/svg}"


class DashboardTests(TestCase):
    def check_svg(self, data):
        self.assertLess(len(data), 20000)
        root = ET.fromstring(data)
        self.assertEqual(root.tag, NS+"svg")
        self.assertEqual(root.get("role"), "img")
        self.assertTrue(root.findtext(NS+"title"))
        self.assertTrue(root.findtext(NS+"desc"))
        self.assertTrue(root.get("viewBox"))
        self.assertNotRegex(data.lower(), r"<script|javascript:|@import|url\((?!#)|https:|"
                            r"href=|on\w+=|github_pat_|gh[pousr]_|bearer |authorization|nan\b|infinity")
        return root

    def test_all_assets_and_readme(self):
        readme = (OUTPUT.parents[1]/"README.md").read_text(encoding="utf-8")
        files = list(OUTPUT.glob("*-*.svg"))
        self.assertEqual(len(files), 20)
        for path in files:
            self.assertIn("assets/statistics/"+path.name, readme)
            image = path.read_text(encoding="utf-8")
            root = self.check_svg(image)
            if "dark" in path.name:
                other = ET.parse(path.with_name(path.name.replace("dark", "light"))).getroot()
                self.assertEqual(list(root.itertext()), list(other.itertext()))
            self.assertEqual(root.get("viewBox").split()[2], "500" if "mobile" in path.name else "800")
        self.assertEqual(len(re.findall(r'<img [^>]*assets/statistics/[^>]+alt="[^"]+"', readme)), 5)

    def test_synthetic_zero_and_large(self):
        stamp = datetime(2024, 12, 31, tzinfo=timezone.utc)
        for n in (0, 10**7):
            days = tuple((stamp.date()-timedelta(days=i), n) for i in reversed(range(366)))
            p = Portfolio(1, 0, 0, 0, 0, int(bool(n)), {"A & B": n})
            files = dict(images(Snapshot(days, p, (), stamp)))
            self.assertEqual(len(files), 20)
            for name, asset in files.items():
                root = self.check_svg(asset.decode())
                if name.startswith("recent-"):
                    self.assertEqual(len(root.findall(NS+"circle")), 30)
                if name.startswith("statistics-"):
                    self.assertIn(str(n*366), root.findtext(NS+"desc"))
                if name.startswith("languages-") and not n:
                    self.assertIn(b"No language bytes", asset)
