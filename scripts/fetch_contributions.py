"""Read calendar-only GraphQL fields via gh and check anonymous visibility."""
import json
from html.parser import HTMLParser
import os
import re
import subprocess
import urllib.request

from scripts.contribution_calendar import MAX_DAYS, require, validate

USER = "AtharvaPatil7967"
QUERY = """
query($login:String!) {
  user(login:$login) {
    contributionsCollection {
      startedAt endedAt
      contributionCalendar {
        colors totalContributions
        months { name firstDay totalWeeks }
        weeks {
          firstDay
          contributionDays { date weekday contributionCount contributionLevel color }
        }
      }
    }
  }
}
"""


class PublicGrid(HTMLParser):
    """Match dates to tooltips by id, independent of row order."""
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.target = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a:
            require(a["id"] not in self.cells, "Duplicate public cell")
            self.cells[a["id"]] = (a["data-date"], int(a["data-level"]))
        if tag == "tool-tip":
            self.target = a.get("for")

    def handle_data(self, data):
        match = re.match(r"\s*(No|[0-9,]+) contributions? on ", data)
        if self.target and match:
            n = match[1].replace(",", "")
            self.counts[self.target] = 0 if n == "No" else int(n)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.target = None


def check_public(calendar, html):
    grid = PublicGrid()
    grid.feed(html)
    grid.close()
    require(grid.cells.keys() <= grid.counts.keys(), "Missing public count")
    public = {day: (grid.counts[key], level) for key, (day, level) in grid.cells.items()}
    # Compare all information that will appear in the images. Individual
    # counts can differ by day across GitHub views and stay in memory only.
    require(len(grid.cells) == len(public) == len(calendar.days)
            and set(public) == {str(d.date) for d in calendar.days}
            and sum(n for n, _ in public.values()) == calendar.total
            and all((bool(public[str(d.date)][0]), public[str(d.date)][1])
                    == (bool(d.count), d.level) for d in calendar.days),
            "Public calendar differs. Skipping generation.")
    differences = sum(public[str(d.date)][0] != d.count for d in calendar.days)
    print(f"Public total, dates, occupancy and levels verified. Daily count differences: {differences}")


def fetch():
    env = dict(os.environ, GH_PROMPT_DISABLED="1")
    for key in ("GH_DEBUG", "DEBUG", "GH_FORCE_TTY"):
        env.pop(key, None)
    try:
        result = subprocess.run(
            ["gh", "api", "--hostname", "github.com", "graphql", "-f", "query=" + QUERY,
             "-f", "login=" + USER], capture_output=True, timeout=35, env=env)
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError("GitHub CLI unavailable or timed out") from None
    # Never forward raw CLI output, headers or response errors.
    if b"rate limit" in (result.stderr + result.stdout).lower() or b"RATE_LIMITED" in result.stdout:
        raise RuntimeError("GitHub rate limit reached. Retry after reset.")
    if result.returncode:
        raise RuntimeError("GraphQL unavailable. Check GitHub CLI authentication and connectivity.")
    try:
        response = json.loads(result.stdout)
        require(not response.get("errors"), "GraphQL error")
        calendar = validate(response["data"]["user"]["contributionsCollection"])
        require(365 <= len(calendar.days) <= MAX_DAYS, "Incomplete rolling year")
    except (KeyError, AttributeError, TypeError, ValueError):
        raise RuntimeError("GraphQL failed calendar validation") from None
    try:
        request = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                         headers={"Accept-Language": "en-US"})
        with urllib.request.urlopen(request, timeout=25) as page:
            check_public(calendar, page.read().decode("utf-8"))
    except (OSError, ValueError, KeyError, TypeError):
        raise RuntimeError("Cannot verify public calendar parity. Assets unchanged.") from None
    return calendar
