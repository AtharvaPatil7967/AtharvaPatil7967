"""Synthetic records for isolated tests only."""
from datetime import date, timedelta
from scripts.contribution_calendar import LEVELS

COLORS = ["#9be9a8", "#40c463", "#30a14e", "#216e39"]


def sample(n=366, start=date(2023, 12, 28), count=lambda i: i % 5):
    weeks, months, total = [], [], 0
    for i in range(n):
        today = start + timedelta(days=i)
        row = (today.weekday()+1) % 7
        if not i or not row:
            weeks.append(dict(firstDay=str(today), contributionDays=[]))
            first = str(today.replace(day=1))
            if not months or months[-1]["firstDay"] != first:
                name = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[today.month-1]
                months.append(dict(firstDay=first, name=name, totalWeeks=0))
            months[-1]["totalWeeks"] += 1
        value = count(i)
        total += value
        level = min(value, 4)
        weeks[-1]["contributionDays"].append(dict(
            date=str(today), weekday=row, contributionCount=value,
            contributionLevel=LEVELS[level], color=COLORS[level-1] if level else "#ebedf0"))
    return dict(startedAt=f"{start}T00:00:00Z", endedAt=f"{today}T23:59:59Z",
                contributionCalendar=dict(colors=COLORS.copy(), totalContributions=total,
                                          weeks=weeks, months=months))
