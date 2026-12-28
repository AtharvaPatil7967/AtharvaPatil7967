from datetime import date, timedelta
from unittest import TestCase
from scripts.calculate_statistics import monthly, weekly, recent, weekdays


class ActivityTests(TestCase):
    def test_months_and_years(self):
        start = date(2023, 12, 30)
        days = tuple((start+timedelta(days=i), 1) for i in range(63))
        self.assertEqual(list(monthly(days).values()), [2, 31, 29, 1])
        self.assertEqual(list(weekly(days).values()), [2]+8*[7]+[5])
        self.assertEqual(weekdays(days), (9,)*7)
        self.assertEqual(recent(days)[0][0], date(2024, 2, 1))

    def test_zero_month_and_exact_trend(self):
        days = tuple((date(2024, 1, 1)+timedelta(days=i), 7 if i == 30 else 0) for i in range(61))
        self.assertEqual(list(monthly(days).values()), [7, 0, 0])
        self.assertEqual(len(recent(days)), 30)
        self.assertEqual(recent(days), days[31:])
        self.assertEqual(sum(weekly(days).values()), 7)
        self.assertEqual(weekdays(days)[2], 7)
        self.assertEqual(recent(days[:2]), days[:2])
        with self.assertRaises(ValueError):
            recent(days, 0)
