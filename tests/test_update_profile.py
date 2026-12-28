"""Offline failure and regression tests for the release pipeline."""
from contextlib import ExitStack
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
import re
from shutil import copy2
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import update_profile as pipeline
from scripts.contribution_calendar import validate
from scripts.fetch_github_statistics import Portfolio, Snapshot, public_calendar, fetch
from tests.fixtures import sample


def snapshot(count=366):
    cal = validate(sample(count, date(2025, 12, 21)))
    days = tuple((d.date, d.count) for d in cal.days)
    return Snapshot(days, Portfolio(2, 1, 0, 1, 0, 1, {"Python": 100}), (),
                    datetime(2026, 12, 27, tzinfo=timezone.utc), cal)


class RefreshTests(TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        for folder in ("assets", "scripts", "tests", "docs", ".github"):
            (self.root/folder).mkdir()
        for path in pipeline.FILES:
            target = self.root/path
            target.parent.mkdir(parents=True, exist_ok=True)
            copy2(pipeline.ROOT/path, target)
        self.source = stack.enter_context(patch.object(pipeline, "fetch", return_value=snapshot()))
        self.scope = stack.enter_context(patch.object(pipeline, "public_scope"))
        # Never recurse into the suite from an integration test.
        self.tests = stack.enter_context(patch.object(pipeline, "regression"))
        stack.enter_context(patch("builtins.print"))
        self.original = self.contents()

    def contents(self):
        return {path: (self.root/path).read_bytes() for path in pipeline.FILES}

    def test_single_collection_and_idempotency(self):
        self.assertTrue(pipeline.refresh(self.root, repeat=True))
        self.source.assert_called_once()
        self.scope.assert_called_once()
        self.tests.assert_called_once()
        once = self.contents()
        self.assertEqual([], pipeline.refresh(self.root))
        self.assertEqual(once, self.contents())
        for marker, side in ((pipeline.BEGIN, 0), (pipeline.END, 1)):
            self.assertEqual(once[pipeline.README].split(marker.encode())[side],
                             self.original[pipeline.README].split(marker.encode())[side])

    def test_full_week_dry_run(self):
        self.source.return_value = snapshot(371)
        self.assertTrue(pipeline.refresh(self.root, dry_run=True))
        self.assertEqual(self.contents(), self.original)

    def test_failure_before_install(self):
        for step in (self.source, self.scope, self.tests):
            step.side_effect = RuntimeError("deliberate test failure")
            with self.assertRaises(RuntimeError):
                pipeline.refresh(self.root)
            self.assertEqual(self.contents(), self.original)
            step.side_effect = None
        with patch.object(pipeline, "images", return_value=[]):
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                pipeline.refresh(self.root)
        self.assertEqual(self.contents(), self.original)

    def test_corrupt_candidate(self):
        self.tests.side_effect = lambda stage: (stage/pipeline.FILES[1]).write_bytes(b"invalid")
        with self.assertRaisesRegex(ValueError, "Candidate changed"):
            pipeline.refresh(self.root)
        self.assertEqual(self.contents(), self.original)

    def test_failed_replacement_restores_originals(self):
        move = Path.replace
        calls = []

        def interrupt(path, destination):
            calls.append(path)
            if len(calls) == 3:
                raise OSError("disk unavailable")
            return move(path, destination)

        with patch.object(Path, "replace", interrupt), self.assertRaises(OSError):
            pipeline.refresh(self.root)
        self.assertGreater(len(calls), 3)
        self.assertEqual(self.contents(), self.original)
        self.assertFalse((self.root/".profile-refresh").exists())

    def test_concurrent_run(self):
        with pipeline.workspace(self.root):
            with self.assertRaisesRegex(RuntimeError, "already active"):
                pipeline.refresh(self.root)
        self.source.assert_not_called()
        self.assertEqual(self.contents(), self.original)

    def test_missing_or_empty_source(self):
        self.source.return_value = replace(snapshot(), days=())
        with self.assertRaises(ValueError):
            pipeline.refresh(self.root)
        self.source.return_value = replace(snapshot(), portfolio=Portfolio(0, 0, 0, 0, 0, 0, {}))
        with self.assertRaises(ValueError):
            pipeline.refresh(self.root)
        self.assertEqual(self.contents(), self.original)


class SafetyTests(TestCase):
    def test_reviewed_delta_only(self):
        cal = validate(sample(2, date(2026, 9, 19), lambda i: (10, 30)[i]))
        levels = {d.date: d.level for d in cal.days}
        days = tuple(zip(levels, (11, 29)))
        aligned, differences = public_calendar(days, levels, cal)
        self.assertEqual([d.count for d in aligned.days], [11, 29])
        self.assertEqual(len(differences), 2)
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            public_calendar(tuple(zip(levels, (12, 28))), levels, cal)
        with self.assertRaisesRegex(ValueError, "intensity"):
            public_calendar(days, {}, cal)

    def test_missing_hosted_authentication(self):
        with patch.dict("os.environ", {"GITHUB_ACTIONS": "true", "GH_TOKEN": ""}):
            with self.assertRaisesRegex(RuntimeError, "authentication"):
                fetch()

    def test_svg_rejection(self):
        for item in ("<script/>", '<image href="x"/>', '<g onload="test"/>', '<style>@import x</style>'):
            image = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><title>T</title><desc>D</desc>{item}</svg>'
            with self.assertRaises(ValueError):
                pipeline.validate_svg(image.encode())

    def test_action_guards(self):
        workflow = (pipeline.ROOT/".github/workflows/update-profile.yml").read_text(encoding="utf8")
        actions = re.findall(r"uses: (\S+)", workflow)
        self.assertTrue(actions)
        for action in actions:
            self.assertRegex(action, r"^actions/[a-z-]+@[a-f0-9]{40}$")
        self.assertEqual(workflow.count("contents: write"), 1)
        self.assertEqual(workflow.count("vars.PROFILE_WRITES_ENABLED == 'true'"), 2)
        self.assertNotIn("pull_request_target", workflow)
        self.assertNotIn("--force", workflow)
        self.assertIn("github-actions[bot]", workflow)
        self.assertIn("cancel-in-progress: false", workflow)
