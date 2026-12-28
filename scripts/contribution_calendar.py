"""Validation and Sunday-first layout for GitHub's rolling calendar."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import re

LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
# GitHub dark theme --contribution-default-bgColor-0 through -4.
DARK = ("#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364")
Point = tuple[int, int]
# The first week may start up to six days before a rolling leap year.
MAX_DAYS = 366 + 6


@dataclass(frozen=True)
class Day:
    date: date
    point: Point
    count: int
    level: int
    color: str


@dataclass(frozen=True)
class Calendar:
    days: tuple[Day, ...]
    palette: tuple[str, ...]
    total: int
    months: tuple[tuple[int, str], ...]

    @property
    def width(self):
        return self.days[-1].point[0] + 1

    @property
    def empty(self):
        return {d.point for d in self.days if not d.count}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate(collection):
    """Fail closed. Never manufacture missing cells or guess their levels."""
    try:
        return _parse(collection)
    except (TypeError, KeyError, AttributeError, IndexError, OverflowError) as exc:
        raise ValueError("Incomplete calendar response") from exc


def _parse(collection):
    raw = collection["contributionCalendar"]
    colors = raw["colors"]
    require(isinstance(colors, list) and len(set(colors)) == len(colors) == 4, "Invalid palette")
    require(all(re.fullmatch("#[a-fA-F0-9]{6}", c) for c in colors), "Invalid color")
    total = raw["totalContributions"]
    require(type(total) is int and total >= 0, "Invalid total")
    days, months = [], []
    boundaries = Counter()
    neutral = None
    for x, week in enumerate(raw["weeks"]):
        entries = week["contributionDays"]
        require(1 <= len(entries) <= 7 and week["firstDay"] == entries[0]["date"], "Bad week")
        first = date.fromisoformat(week["firstDay"]).replace(day=1)
        boundaries[first] += 1
        if boundaries[first] == 1:
            months.append((x, first))
        for entry in entries:
            current = date.fromisoformat(entry["date"])
            row = (current.weekday() + 1) % 7
            require(type(entry["weekday"]) is int and row == entry["weekday"], "Bad weekday")
            if days:
                require(current == days[-1].date + timedelta(days=1), "Missing or duplicate day")
                require(x == days[-1].point[0] + (row == 0), "Week misaligned")
            count = entry["contributionCount"]
            level = LEVELS.index(entry["contributionLevel"])
            color = entry["color"]
            require(type(count) is int and count >= 0 and bool(count) == bool(level), "Bad count")
            if not level:
                require(re.fullmatch("#[a-fA-F0-9]{6}", color) and color not in colors, "Bad neutral")
                neutral = neutral or color
            require(color == (colors[level - 1] if level else neutral), "Inconsistent intensity")
            days.append(Day(current, (x, row), count, level, color))

    require(1 <= len(days) <= MAX_DAYS and sum(d.count for d in days) == total, "Invalid range or sum")
    # GitHub returns UTC instants bounding full local days. Derive the offset
    # from midnight, allowing a DST difference at the other end.
    start = datetime.fromisoformat(collection["startedAt"])
    end = datetime.fromisoformat(collection["endedAt"])
    midnight = datetime.combine(days[0].date, datetime.min.time(), timezone.utc)
    shift = midnight - start
    require(-timedelta(hours=12) <= shift <= timedelta(hours=14), "Bad start boundary")
    finish = midnight + timedelta(days=len(days))
    require(start <= end and abs(finish - (end + shift)) <= timedelta(hours=1, seconds=1),
            "Bad end boundary")
    require(len(raw["months"]) == len(months), "Invalid month count")
    labels = []
    for (x, first), month in zip(months, raw["months"]):
        name = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[first.month - 1]
        require(month["firstDay"] == first.isoformat() and month["name"] == name
                and month["totalWeeks"] == boundaries[first], "Bad month boundary")
        labels.append((x, name))
    return Calendar(tuple(days), (neutral or "#ebedf0", *colors), total, tuple(labels))
