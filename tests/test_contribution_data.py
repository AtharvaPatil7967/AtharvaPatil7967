import json
from subprocess import CompletedProcess, TimeoutExpired
from unittest import TestCase
from unittest.mock import patch

from scripts.contribution_calendar import validate
from scripts.fetch_contributions import check_public, fetch
from tests.fixtures import sample


class DataTests(TestCase):
    def test_missing_day_or_week(self):
        for key in ("day", "week"):
            raw = sample()
            weeks = raw["contributionCalendar"]["weeks"]
            if key == "day":
                del weeks[2]["contributionDays"][2]
            else:
                del weeks[3]
            with self.assertRaises(ValueError):
                validate(raw)

    def test_malformed_day(self):
        for key, val in (("date", "2024-02-30"), ("weekday", 6), ("contributionCount", -1),
                         ("contributionCount", True), ("contributionCount", 0),
                         ("contributionLevel", "UNKNOWN"), ("color", "url(bad)")):
            raw = sample()
            raw["contributionCalendar"]["weeks"][0]["contributionDays"][1][key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(raw)

    def test_bad_metadata(self):
        for key, val in (("weeks", []), ("months", []), ("colors", ["#abcdef"]*4),
                         ("totalContributions", 0), ("totalContributions", 1.0)):
            raw = sample()
            raw["contributionCalendar"][key] = val
            with self.assertRaises(ValueError):
                validate(raw)
        for key in ("startedAt", "endedAt"):
            raw = sample()
            raw[key] = "2024-06-01T00:00:00Z"
            with self.assertRaises(ValueError):
                validate(raw)

    @patch("scripts.fetch_contributions.subprocess.run")
    def test_api_errors(self, run):
        for error in (OSError(), TimeoutExpired("gh", 35)):
            run.side_effect = error
            with self.assertRaisesRegex(RuntimeError, "unavailable"):
                fetch()
        run.side_effect = None
        for status, body in [(1, b"rate limit"), (1, b"private-error"),
                             (0, b'{"errors":[{}]}'), (0, b"{}"), (0, b"bad json"),
                             (0, json.dumps({"data":{"user":{"contributionsCollection":sample(3)}}}).encode())]:
            run.return_value = CompletedProcess([], status, body, b"secret-error")
            with self.assertRaises(RuntimeError) as caught:
                fetch()
            self.assertNotIn("secret-error", str(caught.exception))
            if body == b"rate limit":
                self.assertIn("rate limit", str(caught.exception))

    def test_public_guard(self):
        calendar = validate(sample(2))
        html = ('<td id="a" data-date="2023-12-28" data-level="0"></td>'
                '<td id="b" data-date="2023-12-29" data-level="1"></td>'
                '<tool-tip for="b">1 contribution on Dec 29.</tool-tip>'
                '<tool-tip for="a">No contributions on Dec 28.</tool-tip>')
        check_public(calendar, html)
        for mismatch in ("", html.replace("1 contribution", "2 contributions"),
                         html.replace('level="1"', 'level="2"'), html.replace("12-29", "12-30")):
            with self.assertRaises(ValueError):
                check_public(calendar, mismatch)
