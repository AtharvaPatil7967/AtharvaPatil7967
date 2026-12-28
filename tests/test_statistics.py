from datetime import date, timedelta
from subprocess import CompletedProcess, TimeoutExpired
from unittest import TestCase
from unittest.mock import patch

from scripts.calculate_statistics import metrics
from scripts.contribution_calendar import validate
from scripts.fetch_github_statistics import graphql, reconcile
from tests.fixtures import sample


def series(*counts):
    return tuple((date(2026, 9, 19)+timedelta(days=i), n) for i, n in enumerate(counts))


class StatisticsTests(TestCase):
    def test_zero(self):
        m = metrics(series(0, 0, 0))
        self.assertEqual((m.total, m.active, m.inactive, m.longest, m.current), (0, 0, 3, 0, 0))
        self.assertEqual((m.daily, m.per_active, m.percent, m.best), (0, 0, 0, None))

    def test_single_day(self):
        m = metrics(series(0, 7, 0))
        self.assertEqual((m.active, m.per_active, m.best), (1, 7, (date(2026, 9, 20), 7)))
        self.assertAlmostEqual(m.percent, 100/3)
        self.assertAlmostEqual(m.daily, 7/3)

    def test_streaks_and_tie(self):
        days = series(5, 5, 4, 0, 1, 1)
        m = metrics(days)
        self.assertEqual((m.longest, m.current, m.best), (3, 2, days[0]))
        self.assertEqual(m.per_active, 16/5)

    def test_grace_only_for_incomplete_zero(self):
        self.assertEqual(metrics(series(1, 2, 0)).current, 0)
        self.assertEqual(metrics(series(1, 2, 0), True).current, 2)
        self.assertEqual(metrics(series(1, 2, 3), True).current, 3)
        self.assertEqual(metrics(series(1, 2, 0, 0), True).current, 0)

    def test_large_counts(self):
        self.assertEqual(metrics(series(10**12, 0, 7)).total, 10**12+7)

    def test_conflict(self):
        public = series(11, 29)
        cal = validate(sample(2, public[0][0], lambda i: (10, 30)[i]))
        self.assertEqual(reconcile(public, cal), ((public[0][0], 11, 10), (public[1][0], 29, 30)))
        self.assertEqual(metrics(public).best, public[-1])
        for bad in (series(10), series(11, 30), series(40, 0)):
            with self.assertRaises(ValueError):
                reconcile(bad, cal)

    def test_invalid_data(self):
        for bad in ((), series(1, -1), series(1, 2, 3)[::2], series(True)):
            with self.assertRaises(ValueError):
                metrics(bad)

    @patch("scripts.fetch_github_statistics.subprocess.run")
    def test_fail_closed(self, run):
        for rc, message in ((1, b"no authentication"), (1, b"HTTP 429"),
                            (0, b'{"errors":[{"type":"RATE_LIMITED"}]}'),
                            (0, b'{"data":{},"errors":[{}]}'), (0, b"invalid")):
            run.return_value = CompletedProcess([], rc, message, b"sensitive")
            with self.assertRaises(RuntimeError) as caught:
                graphql("test")
            self.assertNotIn("sensitive", str(caught.exception))
            if b"429" in message or b"RATE_LIMITED" in message:
                self.assertIn("rate limit", str(caught.exception))
        for error in (TimeoutExpired("gh", 1), FileNotFoundError()):
            run.side_effect = error
            with self.assertRaises(RuntimeError):
                graphql("test")
