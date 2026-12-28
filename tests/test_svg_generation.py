from copy import deepcopy
import re
from unittest import TestCase
from xml.etree import ElementTree as ET

from scripts.contribution_calendar import DARK, MAX_DAYS, validate
from scripts.generate_contribution_svg import OUTPUT, center, render
from scripts.snake_pathfinding import plan
from tests.fixtures import sample


def cells(root):
    return [(float(e.get("x")) + 7.5, float(e.get("y")) + 7.5, e.get("fill"))
            for e in root.findall('.//*[@class="day"]')]


class SVGTests(TestCase):
    def test_every_intensity_and_original_count_preserved(self):
        raw = sample()
        original = deepcopy(raw)
        cal = validate(raw)
        route = plan(cal.empty)
        for dark in (True, False):
            palette = DARK if dark else cal.palette
            for animated in (True, False):
                root = ET.fromstring(render(cal, route, dark, animated))
                self.assertEqual(cells(root), [(*center(d.point), palette[d.level]) for d in cal.days])
                self.assertIn(str(cal.total), root[0].text)
        self.assertEqual(raw, original)

    def test_motion_choices(self):
        for empty_count in (0, 1, 2, 5, 366):
            cal = validate(sample(count=lambda i: int(i >= empty_count)))
            route = plan(cal.empty)
            image = render(cal, route, True, True)
            self.assertEqual("offset-path" in image, empty_count > 1)
            if 1 < empty_count < 6:
                self.assertIn("offset-distance:100%;opacity:0", image)
            if empty_count == 366:
                self.assertIn("offset-distance:100%;opacity:1", image)
            self.assertEqual(image, render(cal, route, True, True))

    def test_checked_in_assets(self):
        for theme in ("dark", "light"):
            pair = []
            for prefix in ("", "static-"):
                data = (OUTPUT / f"contribution-{prefix}{theme}.svg").read_text()
                self.assertLess(len(data.encode()), 100000)
                root = ET.fromstring(data)
                self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
                self.assertNotRegex(data.lower(), r"<script|javascript:|href=|url\(|@import|https:|"
                                    r"on\w+=|github_pat_|gh[pousr]_|bearer |authorization")
                pair.append(cells(root))
                self.assertTrue(365 <= len(pair[-1]) <= MAX_DAYS)
                self.assertEqual(len(pair[-1]), len(set((x, y) for x, y, _ in pair[-1])))
                if prefix:
                    self.assertNotIn("@keyframes", data)
                    self.assertNotIn('class="segment"', data)
                else:
                    self.assertIn("prefers-reduced-motion:no-preference", data)
                    self.assertEqual(data.count("@keyframes boot"), 1)
                    self.assertNotIn("infinite", re.search(r"animation:boot[^}]+", data)[0])
                    delays = [float(t) for t in re.findall(r"--delay:([0-9.]+)s", data)]
                    self.assertEqual(sorted(set(delays)), delays)
                    self.assertTrue(2 <= delays[-1]+.43 <= 4)
                    if 'class="segment"' in data:
                        self.assertIn("linear infinite", data)
            self.assertEqual(*pair)
