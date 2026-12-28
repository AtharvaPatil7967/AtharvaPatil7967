"""Phase 3 public statistics. No private repository metadata is requested."""
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
import json
import os
import subprocess
import urllib.request

from scripts.calculate_statistics import Daily, language_bytes, validate_days
from scripts.contribution_calendar import Calendar, MAX_DAYS, require, validate
from scripts.fetch_contributions import USER, PublicGrid, QUERY

LANGUAGES = """
  totalSize totalCount pageInfo { hasNextPage endCursor }
  edges { size node { name } }
"""
REPOS = """
query($login:String!, $cursor:String) {
  user(login:$login) {
    repositories(first:100,after:$cursor,privacy:PUBLIC,ownerAffiliations:[OWNER]) {
      totalCount pageInfo { hasNextPage endCursor }
      nodes {
        id name isPrivate isFork isArchived isTemplate isMirror stargazerCount forkCount
        languages(first:100) { """ + LANGUAGES + """ }
      }
    }
  }
}
"""
MORE_LANGUAGES = """
query($id:ID!, $cursor:String!) {
  node(id:$id) { ... on Repository {
    languages(first:100,after:$cursor) { """ + LANGUAGES + """ }
  } }
}
"""


def graphql(query, **variables):
    env = dict(os.environ, GH_PROMPT_DISABLED="1")
    for key in ("GH_DEBUG", "GH_FORCE_TTY", "DEBUG"):
        env.pop(key, None)
    command = ["gh", "api", "--hostname", "github.com", "graphql", "-f", "query="+query]
    for key, value in variables.items():
        if value is not None:
            command.extend(("-f", f"{key}={value}"))
    try:
        result = subprocess.run(command, capture_output=True, env=env, timeout=35)
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError("GitHub CLI missing or timed out") from None
    error = (result.stderr + (result.stdout if result.returncode or b'"errors"' in result.stdout else b"")).lower()
    if any(word in error for word in (b"rate limit", b"rate_limit", b"http 429")):
        raise RuntimeError("GitHub rate limit reached. Wait for reset before retrying.")
    if result.returncode:
        raise RuntimeError("Check GitHub CLI authentication and connectivity")
    try:
        response = json.loads(result.stdout)
        if response.get("errors") or not response.get("data"):
            raise ValueError()
        return response["data"]
    except (AttributeError, ValueError):
        raise RuntimeError("GitHub returned incomplete data") from None


def public_days():
    grid = PublicGrid()
    request = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                     headers={"Accept-Language": "en-US"})
    try:
        with urllib.request.urlopen(request, timeout=30) as page:
            grid.feed(page.read().decode("utf-8"))
        grid.close()
        days = tuple(sorted((date.fromisoformat(day), grid.counts[key])
                            for key, (day, _) in grid.cells.items()))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Public calendar unavailable (HTTP {exc.code})") from None
    except (OSError, KeyError, ValueError):
        raise RuntimeError("Cannot validate anonymous calendar") from None
    validate_days(days)
    require(365 <= len(days) <= MAX_DAYS, "Incomplete public calendar")
    levels = {date.fromisoformat(day): level for day, level in grid.cells.values()}
    return days, levels


def reconcile(days, calendar):
    """Only public numbers flow into the dashboard. Record deltas separately."""
    validate_days(days)
    require(tuple(d for d, _ in days) == tuple(d.date for d in calendar.days),
            "Different calendar windows")
    require(sum(n for _, n in days) == calendar.total, "Calendar totals differ")
    require(all(bool(n) == bool(d.count) for (_, n), d in zip(days, calendar.days)),
            "Calendar occupancy differs")
    return tuple((dt, n, d.count) for (dt, n), d in zip(days, calendar.days) if n != d.count)


def connection(first, load, field):
    page, cursors = first, set()
    count = 0
    while True:
        require(page["totalCount"] == first["totalCount"], "Count changed during paging")
        for item in page[field]:
            count += 1
            yield item
        info = page["pageInfo"]
        if info["hasNextPage"] is False:
            break
        cursor = info["endCursor"]
        require(cursor and cursor not in cursors and page[field], "Stalled pagination")
        cursors.add(cursor)
        page = load(cursor)
    require(count == first["totalCount"], "Incomplete connection")


def sizes(repo):
    def more(cursor):
        return graphql(MORE_LANGUAGES, id=repo["id"], cursor=cursor)["node"]["languages"]

    data = repo["languages"]
    entries = {}
    for edge in connection(data, more, "edges"):
        name = edge["node"]["name"]
        require(name not in entries, "Duplicate language")
        entries[name] = edge["size"]
    require(sum(entries.values()) == data["totalSize"], "Language total differs")
    return entries


@dataclass(frozen=True)
class Portfolio:
    repositories: int
    stars: int
    forks: int
    prs: int
    issues: int
    counted: int
    languages: dict[str, int]


def repositories(prs, issues):
    def page(cursor=None):
        return graphql(REPOS, login=USER, cursor=cursor)["user"]["repositories"]

    seen, selected = set(), []
    stars = forks = 0
    for repo in connection(page(), page, "nodes"):
        require(repo["isPrivate"] is False and repo["id"] not in seen, "Unexpected repository")
        seen.add(repo["id"])
        require(all(type(repo[k]) is int and repo[k] >= 0 for k in ("stargazerCount", "forkCount")),
                "Invalid repository metric")
        stars += repo["stargazerCount"]
        forks += repo["forkCount"]
        if repo["name"].casefold() == USER.casefold() or any(
                repo[k] for k in ("isFork", "isMirror", "isTemplate", "isArchived")):
            continue
        data = sizes(repo)
        if data:
            selected.append(data)
    require(all(type(n) is int and n >= 0 for n in (prs, issues)), "Invalid search counts")
    return Portfolio(len(seen), stars, forks, prs, issues, len(selected), language_bytes(selected))


@dataclass(frozen=True)
class Snapshot:
    days: Daily
    portfolio: Portfolio
    differences: tuple
    retrieved: datetime
    calendar: Calendar | None = None

    @property
    def incomplete(self):
        return self.days[-1][0] == self.retrieved.date()


def public_calendar(days, levels, calendar):
    """Use public counts and intensities after checking the authenticated layout."""
    differences = reconcile(days, calendar)
    require(all(levels.get(d.date) == d.level for d in calendar.days), "Public intensity differs")
    known = ((date(2026, 9, 19), 11, 10), (date(2026, 9, 20), 29, 30))
    require(not differences or differences == known, "Unreviewed daily discrepancy")
    aligned = tuple(replace(day, count=count) for day, (_, count) in zip(calendar.days, days))
    return replace(calendar, days=aligned), differences


def fetch():
    if os.getenv("GITHUB_ACTIONS") == "true" and not os.getenv("GH_TOKEN"):
        raise RuntimeError("Missing workflow authentication for GitHub CLI")
    print("Checking anonymous contribution dates and daily counts")
    days, levels = public_days()
    start, end = days[0][0], days[-1][0]
    # Pin the authenticated window to the anonymous view, even across midnight.
    query = QUERY.replace("contributionsCollection {",
                          f'contributionsCollection(from:"{start}T00:00:00Z",to:"{end}T23:59:59Z") {{')
    searches = "".join(
        f'{alias}:search(type:ISSUE,query:"is:public author:{USER} is:{kind}",first:1){{issueCount}} '
        for alias, kind in (("prs", "pr"), ("issues", "issue")))
    print("Checking GraphQL calendar, public PR and issue search")
    result = graphql(query.replace("user(login:", searches+"user(login:"), login=USER)
    calendar = validate(result["user"]["contributionsCollection"])
    calendar, differences = public_calendar(days, levels, calendar)
    print("Checking owned public repositories and language bytes")
    portfolio = repositories(result["prs"]["issueCount"], result["issues"]["issueCount"])
    stamp = datetime.now(timezone.utc).replace(microsecond=0)
    require(0 <= (stamp.date()-end).days <= 1, "Stale or future public window")
    return Snapshot(days, portfolio, differences, stamp, calendar)
