from datetime import date
from unittest import TestCase
from scripts.contribution_calendar import validate
from tests.fixtures import sample


class LayoutTests(TestCase):
    def test_partial_weeks_and_leap(self):
        cal = validate(sample())
        self.assertEqual(cal.days[0].point, (0, 4))
        self.assertEqual(cal.days[-1].point, (52, 5))
        self.assertEqual(cal.width, 53)
        self.assertEqual(cal.months[:2], ((0, "Dec"), (2, "Jan")))
        self.assertEqual(cal.days[63].date, date(2024, 2, 29))
        self.assertEqual(len({d.point for d in cal.days}), 366)
        self.assertNotIn((0, 3), cal.empty)
        self.assertNotIn((52, 6), cal.empty)

    def test_54_columns(self):
        cal = validate(sample(start=date(2022, 1, 1)))
        self.assertEqual(cal.width, 54)
        self.assertEqual(cal.days[-1].point, (53, 0))

    def test_week_and_month_alignment(self):
        for key in ("weeks", "months"):
            raw = sample()
            raw["contributionCalendar"][key][2]["firstDay"] = "2024-02-02"
            with self.assertRaises(ValueError):
                validate(raw)

    def test_snapshot(self):
        cal = validate(sample(366, date(2025, 12, 28), lambda i: 0))
        self.assertEqual(len(cal.empty), 366)
        self.assertEqual(cal.days[-1].point, (52, 1))
