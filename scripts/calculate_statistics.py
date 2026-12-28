"""Pure calculations on a single, inclusive sequence of public daily counts."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from math import isclose

from scripts.contribution_calendar import require

Daily = tuple[tuple[date, int], ...]


def validate_days(days):
    require(bool(days), "Empty date range")
    for i, (day, n) in enumerate(days):
        require(type(day) is date and type(n) is int and n >= 0, "Invalid date or count")
        require(day == days[0][0] + timedelta(days=i), "Missing or duplicate date")


def aggregate(days, key):
    totals = Counter()
    for day, count in days:
        totals[key(day)] += count
    return dict(totals)


def monthly(days):
    return aggregate(days, lambda d: d.replace(day=1))


def weekly(days):
    return aggregate(days, lambda d: d - timedelta(days=d.weekday()))


def weekdays(days):
    totals = aggregate(days, date.weekday)
    return tuple(totals.get(i, 0) for i in range(7))


def recent(days, length=30):
    require(length > 0, "Invalid trend window")
    return days[-length:]


def streaks(days, incomplete=False):
    running = longest = 0
    for i, (_, count) in enumerate(days):
        if incomplete and i == len(days)-1 and not count:
            break
        running = running + 1 if count else 0
        longest = max(longest, running)
    return running, longest


@dataclass(frozen=True)
class Metrics:
    total: int
    active: int
    inactive: int
    percent: float
    current: int
    longest: int
    best: tuple[date, int] | None
    daily: float
    per_active: float


def metrics(days: Daily, incomplete=False):
    validate_days(days)
    total = sum(n for _, n in days)
    active = sum(n > 0 for _, n in days)
    best = max(days, key=lambda pair: pair[1]) if total else None
    return Metrics(total, active, len(days)-active, active*100/len(days),
                   *streaks(days, incomplete), best, total/len(days),
                   total/active if active else 0.0)


def language_bytes(repositories):
    totals = Counter()
    for sizes in repositories:
        for name, size in sizes.items():
            require(isinstance(name, str) and name and type(size) is int and size >= 0,
                    "Invalid language byte count")
            if size:
                totals[name] += size
    return dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))


def distribution(sizes):
    """Show up to five languages of at least 1%, then a single residual category."""
    ordered = language_bytes([sizes])
    total = sum(ordered.values())
    if not total:
        return []
    rows = [(name, size) for name, size in ordered.items() if size*100 >= total][:5]
    remainder = total - sum(size for _, size in rows)
    if remainder:
        rows.append(("Other", remainder))
    shares = [(name, n, 100*n/total) for name, n in rows]
    require(isclose(sum(s[2] for s in shares), 100), "Incomplete byte distribution")
    return shares
