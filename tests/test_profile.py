"""Offline checks for the Phase 4 public profile."""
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
        self.assertEqual(titles, [f"`01` [Krishi Mitra AI 2]({KRISHI})", f"`02` [RoutineOS 2.0]({ROUTINE})",
                                  f"`03` [Cracking the Daily]({DAILY})"])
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
        self.assertIn("AI &amp; Data Science Developer | AI Engineer Aspirant", README)
        self.assertEqual(README.split("`08 /` Connect")[-1].strip(),
                         f"[GitHub]({OWNER}) · [LinkedIn]({LINKEDIN})")
        self.assertEqual(set(re.findall(r'https?://[^\s)"]+', README)),
                         {LINKEDIN, OWNER, KRISHI, ROUTINE, DAILY, DAILY+"/tree/main/0002-add-two-numbers",
                          DAILY+"/tree/main/0004-median-of-two-sorted-arrays"})

    def test_records(self):
        records = README.split("`05 /`")[1]
        values = ["Second Place", "INNOVERSE: Build the Future", "Krishi Mitra AI · IEEE Student Branch, MMCOE",
                  "11 October 2025", "Third Rank", "Mindstorm 2K25 — Project Competition",
                  "Intelligent Customer Segmentation Dashboard · MMCOE", "26 April 2025",
                  "MCAD Solution", "AI/ML Developer Intern — CAD Automation",
                  "5 January 2026 to 5 March 2026", "Hackathon participation",
                  "Smart India Hackathon 2025", "Internal Hackathon Participant", "19–20 September 2025",
                  "InnoHack 2.0", "Vishwakarma Institute of Technology, Pune", "30–31 July 2025"]
        positions = [records.index(v) for v in values]
        self.assertEqual(positions, sorted(positions))
        self.assertNotRegex(records.split("Hackathon participation")[1].lower(), r"winner|rank|place|award")

    def test_skills_and_assets(self):
        skills = README.split("`03 /`")[1].split("`04 /`")[0]
        self.assertEqual(skills.count("assets/icons/lucide/"), 7)
        self.assertIn("Currently exploring", skills)
        self.assertNotIn("%", skills)
        refs = re.findall(r'(?:src(?:set)?="|\]\()((?:assets|docs)/[^")]+)', README)
        for path in refs:
            self.assertTrue((ROOT/path).is_file(), path)
        for folder in ("projects", "icons/lucide"):
            for path in (ROOT/"assets"/folder).glob("*.svg"):
                svg = path.read_text(encoding="utf-8")
                self.assertIn(path.name, README)
                self.assertLess(len(svg.encode()), 5000)
                root = ET.fromstring(svg)
                self.assertNotRegex(svg.lower(), r"<script|<image|href=|onload|@import|url\((?!#)")
                if folder == "projects":
                    self.assertTrue(root.findtext("{*}title"))
                    self.assertTrue(root.findtext("{*}desc"))
                    self.assertRegex(README, r"!\[Illustration [^\]]+\]\(assets/projects/"+re.escape(path.name))
        self.assertTrue((ROOT/"assets/icons/lucide/LICENSE").is_file())
