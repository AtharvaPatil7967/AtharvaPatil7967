"""Offline checks for the public profile layout, links and assets."""
from hashlib import sha256
from pathlib import Path
import re
from unittest import TestCase
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
OWNER = "https://github.com/AtharvaPatil7967"
DAILY = OWNER + "/cracking-the-daily"
KRISHI = OWNER + "/Krishi-Mitra-AI-2"
ROUTINE = OWNER + "/RoutineOS---2.0"
LINKEDIN = "https://www.linkedin.com/in/atharva-patil-732055374/"


class ProfileTests(TestCase):
    def test_project_order_and_visibility(self):
        projects = README.split("Featured projects\n", 1)[1].split("\n## ", 1)[0]
        titles = re.findall(r"^### (.+)$", projects, re.M)
        self.assertEqual(titles, [f"[Krishi Mitra AI 2]({KRISHI})", f"[RoutineOS 2.0]({ROUTINE})",
                                  f"[Cracking the Daily]({DAILY})"])
        sections = projects.split("\n### ")[1:]
        for section in sections[:2]:
            self.assertNotRegex(section.split("\n", 1)[1], r"https?://|\bhref=|\]\((?!assets/projects/)")
        for section in sections:
            self.assertEqual(section.count("](assets/projects/"), 1)
            self.assertIn(section.count("\n- "), (3, 4, 5))
        self.assertIn("Public repository", sections[2])
        self.assertNotIn("RoutineOS 3.0", README)

    def test_identity_and_contacts(self):
        avatar = ROOT/"assets/avatar/atharva.png"
        self.assertEqual(sha256(avatar.read_bytes()).hexdigest(),
                         "a977bda2b60310ac5e89cd4e401c695c4f2b8188bcdf62ff89d46edda0211370")
        self.assertEqual(README.count('src="assets/avatar/atharva.png"'), 1)
        self.assertTrue(README.startswith("<table>"))
        header = README.split("</table>", 1)[0]
        left, right = re.findall(r"<td [^>]*>(.*?)</td>", header, re.S)
        self.assertIn('src="assets/avatar/atharva.png"', left)
        self.assertEqual(header.count('align="left" valign="middle"'), 2)
        for value in ("<h2>Atharva Patil</h2>", "AI &amp; Data Science Developer | AI Engineer Aspirant",
                      "Pune, Maharashtra, India", "B.E. Artificial Intelligence &amp; Data Science",
                      "MMCOE, Pune", f'<a href="{OWNER}">GitHub</a>', f'<a href="{LINKEDIN}">LinkedIn</a>'):
            self.assertIn(value, right)
            self.assertEqual(README.count(value), 1)
        self.assertEqual(set(re.findall(r'https?://[^\s)"]+', README)),
                         {LINKEDIN, OWNER, KRISHI, ROUTINE, DAILY, DAILY+"/tree/main/0002-add-two-numbers",
                          DAILY+"/tree/main/0004-median-of-two-sorted-arrays"})

    def test_section_order_and_removed_records(self):
        self.assertEqual(re.findall(r"^## <img [^>]+> (.+)$", README, re.M),
                         ["Contribution calendar", "Technology stack", "Featured projects",
                          "GitHub intelligence dashboard"])
        self.assertNotRegex(README.lower(), r"awards|innoverse|mindstorm|professional experience|hackathon|innohack")
        self.assertLess(README.index("</table>"), README.index("assets/contributions/"))
        self.assertLess(README.index("assets/contributions/"), README.index("Technology stack"))
        self.assertLess(README.index("GitHub intelligence dashboard"), README.index("<!-- profile:begin -->"))
        self.assertTrue(README.rstrip().endswith("<!-- profile:end -->"))

    def test_skills_and_assets(self):
        skills = README.split("Technology stack\n", 1)[1].split("Featured projects\n", 1)[0]
        self.assertEqual(skills.count("assets/icons/lucide/"), 7)
        self.assertIn("Currently exploring", skills)
        self.assertNotIn("%", skills)
        refs = re.findall(r'(?:src(?:set)?="|\]\()((?:assets|docs)/[^")]+)', README)
        for path in refs:
            self.assertTrue((ROOT/path).is_file(), path)
        for folder in ("projects", "icons/lucide"):
            for path in (ROOT/"assets"/folder).glob("*.svg"):
                svg = path.read_text(encoding="utf-8")
                if path.name not in {"briefcase-business.svg", "users-round.svg"}:
                    self.assertIn(path.name, README)
                self.assertLess(len(svg.encode()), 5000)
                root = ET.fromstring(svg)
                self.assertNotRegex(svg.lower(), r"<script|<image|href=|onload|@import|url\((?!#)")
                if folder == "projects":
                    self.assertTrue(root.findtext("{*}title"))
                    self.assertTrue(root.findtext("{*}desc"))
                    self.assertRegex(README, r"!\[Illustration [^\]]+\]\(assets/projects/"+re.escape(path.name))
        self.assertTrue((ROOT/"assets/icons/lucide/LICENSE").is_file())
