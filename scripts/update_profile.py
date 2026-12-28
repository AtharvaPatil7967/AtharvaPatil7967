"""One public snapshot, one tested candidate and a reversible local install."""
import argparse
from contextlib import contextmanager
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from time import perf_counter
import urllib.request
from xml.etree import ElementTree as ET

from scripts.calculate_statistics import metrics, monthly, recent, distribution, weekdays
from scripts.contribution_calendar import DARK, MAX_DAYS, require
from scripts.fetch_contributions import USER
from scripts.fetch_github_statistics import fetch
from scripts.generate_activity_charts import period, stamp, WEEK
from scripts.generate_contribution_svg import center, render
from scripts.generate_statistics_svg import images
from scripts.snake_pathfinding import plan

ROOT = Path(__file__).resolve().parents[1]
PANELS = ("statistics", "monthly-activity", "recent-activity", "languages", "consistency")
THEMES = ("dark", "light")
CAL = Path("assets/contributions")
STATS = Path("assets/statistics")
README = Path("README.md")
FILES = (README, *(CAL / f"contribution-{prefix}{theme}.svg"
                   for prefix in ("", "static-") for theme in THEMES),
         *(STATS / f"{panel}-{prefix}{theme}.svg"
           for panel in PANELS for prefix in ("", "mobile-") for theme in THEMES))
BEGIN, END = "<!-- profile:begin -->", "<!-- profile:end -->"


def public_scope(portfolio):
    """Detect silently limited installation-token visibility using independent totals."""
    def count(resource, field):
        try:
            with urllib.request.urlopen("https://api.github.com/" + resource, timeout=20) as response:
                data = json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"Public scope check HTTP {error.code}. Check API limits.") from None
        except (OSError, ValueError):
            raise RuntimeError("Public scope check unavailable") from None
        require(not data.get("incomplete_results", False), "Incomplete public search")
        return data[field]

    require(count(f"users/{USER}", "public_repos") == portfolio.repositories,
            "Repository visibility differs")
    for kind, expected in (("pr", portfolio.prs), ("issue", portfolio.issues)):
        actual = count(f"search/issues?q=author:{USER}+is:{kind}+is:public&per_page=1", "total_count")
        require(actual == expected, "Public search totals differ")


def readme(text, snapshot):
    """Preserve hand-written profile sections and only update analytics captions."""
    require(text.count(BEGIN) == text.count(END) == 1, "Missing analytics markers")
    before, body = text.split(BEGIN)
    body, after = body.split(END)
    days, p = snapshot.days, snapshot.portfolio
    m = metrics(days, snapshot.incomplete)
    peak = f"{m.best[1]} on {stamp(m.best[0], True)}" if m.best else "none"
    trend = recent(days)
    activity = weekdays([(d, int(n > 0)) for d, n in days])
    descriptions = [
        f"{m.total} contributions across {m.active} active days. Current streak {m.current} days, "
        f"longest {m.longest}. Public peak {peak}. Daily average {m.daily:.2f}. "
        f"Public repositories {p.repositories}, stars {p.stars}, forks {p.forks}, "
        f"authored PRs {p.prs} and issues {p.issues}.",
        "Monthly contributions. " + ", ".join(
            f"{stamp(d, True).split(' ', 1)[1]} {n}" for d, n in monthly(days).items()) + ".",
        f"{sum(n for _, n in trend)} contributions from {period(trend)}. Hollow points show zero days. "
        + ", ".join(f"{stamp(day)} ({n})" for day, n in trend if n) + ("." if any(n for _, n in trend) else ""),
        f"Source bytes across {p.counted} repositories. " +
        ", ".join(f"{name} {share:.2f}%" for name, _, share in distribution(p.languages)) + ".",
        f"{m.active} active and {m.inactive} inactive days ({m.percent:.2f}% active). "
        + ", ".join(f"{label} {n}" for label, n in zip(WEEK, activity)) + ".",
    ]
    for name, desc in zip(PANELS, descriptions):
        pattern = rf'(<img width="100%" src="assets/statistics/{name}-light.svg" alt=")[^"]*(">)'
        body, hits = re.subn(pattern, lambda match: match[1]+escape(desc)+match[2], body)
        require(hits == 1, "Missing or duplicate image alternative")
    note = f"I averaged **{m.per_active:.2f} contributions per active day**."
    if snapshot.differences:
        note += (" The public calendar places one September 2026 contribution a day earlier than "
                 "GraphQL. [How the dates were reconciled](docs/PHASE_3_REPORT.md)")
    body, hits = re.subn(r"(?m)^I averaged .*?$", lambda _: note, body)
    require(hits == 1, "Missing activity caption")
    body, hits = re.subn(r"Snapshot through [^·]+ ·", f"Snapshot through {stamp(days[-1][0], True)} ·", body)
    require(hits == 1, "Missing snapshot date")
    return before + BEGIN + body + END + after


def validate_svg(data):
    require(0 < len(data) < 100000, "Invalid SVG size")
    root = ET.fromstring(data)
    require(root.tag == "{http://www.w3.org/2000/svg}svg" and root.get("viewBox")
            and root.findtext("{*}title") and root.findtext("{*}desc"), "Invalid SVG metadata")
    require(not re.search(rb"<script|<!doctype|<foreignObject|href\s*=|\son\w+\s*=|@import|"
                          rb"url\((?!#)|javascript:|github_pat_|gh[pousr]_|bearer ", data, re.I),
            "Unsafe SVG content")
    return root


def build(stage, snapshot):
    calendar, p = snapshot.calendar, snapshot.portfolio
    require(calendar and tuple((d.date, d.count) for d in calendar.days) == snapshot.days,
            "Calendar and dashboard dates or counts differ")
    m = metrics(snapshot.days, snapshot.incomplete)
    require(m.total == calendar.total and 365 <= len(snapshot.days) <= MAX_DAYS, "Invalid calendar")
    require(p.repositories > 0 and p.counted > 0 and sum(p.languages.values()) > 0,
            "Missing public portfolio data")
    route = plan(calendar.empty)
    path = route.points
    require(set(path) <= calendar.empty and len(path) == len(set(path)), "Unsafe or repeated cell")
    for a, b in zip(path, path[1:] + (path[:1] if route.closed else ())):
        require(abs(a[0]-b[0])+abs(a[1]-b[1]) == 1, "Non-adjacent snake cells")
    print(f"{period(snapshot.days)} | {m.total} contributions | {m.active} active days | "
          f"{len(snapshot.differences)} reviewed differences | {len(path)} route cells")
    outputs = {}
    for theme in THEMES:
        dark = theme == "dark"
        palette = DARK if dark else calendar.palette
        for prefix in ("", "static-"):
            data = render(calendar, route, dark, not prefix).encode()
            root = validate_svg(data)
            cells = [(float(r.get("x"))+7.5, float(r.get("y"))+7.5, r.get("fill"))
                     for r in root.findall('.//*[@class="day"]')]
            require(cells == [(*center(d.point), palette[d.level]) for d in calendar.days],
                    "Calendar geometry or intensity changed")
            outputs[CAL / f"contribution-{prefix}{theme}.svg"] = data
    for name, data in images(snapshot):
        validate_svg(data)
        outputs[STATS / name] = data
    original = (stage / README).read_bytes()
    updated = readme(original.decode("utf-8").replace("\r\n", "\n"), snapshot).encode()
    outputs[README] = updated.replace(b"\n", b"\r\n") if b"\r\n" in original else updated
    require(set(outputs) == set(FILES), "Incomplete generated file set")
    for path, data in outputs.items():
        (stage / path).write_bytes(data)


def regression(stage):
    # Execute tests in a separate copy so path-based tests inspect candidate files.
    env = {k: v for k, v in os.environ.items()
           if k not in ("GH_TOKEN", "GITHUB_TOKEN", "PYTHONPATH", "GH_ENTERPRISE_TOKEN")}
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "unittest", "discover",
                             "-s", "tests"], cwd=stage, env=env, timeout=180)
    require(result.returncode == 0, "Staged regression tests failed")


def normalized(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def install(root, stage, changes):
    """Only replace validated files. Keep recoverable originals until all moves succeed."""
    backup = stage.parent / "originals"
    backup.mkdir()
    for path in changes:
        (backup/path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root/path, backup/path)
    replaced = []
    try:
        for path in changes:
            (stage/path).replace(root/path)
            replaced.append(path)
    except BaseException:
        for path in reversed(replaced):
            (backup/path).replace(root/path)
        raise
    finally:
        if len(replaced) == len(changes) or all(not (backup/path).exists() for path in replaced):
            shutil.rmtree(backup)


@contextmanager
def workspace(root):
    lock = root / ".profile-refresh"
    try:
        lock.mkdir()
    except FileExistsError:
        raise RuntimeError("Refresh already active or interrupted. Inspect .profile-refresh.") from None
    try:
        stage = lock / "candidate"
        stage.mkdir()
        for name in ("assets", "docs", "scripts", "tests", ".github"):
            shutil.copytree(root/name, stage/name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(root/README, stage/README)
        yield stage
    finally:
        if not (lock/"originals").exists():
            shutil.rmtree(lock)


def refresh(root=ROOT, *, dry_run=False, repeat=False):
    with workspace(root) as stage:
        initial = {p: normalized(stage/p) for p in FILES}
        started = perf_counter()
        snapshot = fetch()
        print("Checking public repository and authorship scope")
        public_scope(snapshot.portfolio)
        ready = perf_counter()
        build(stage, snapshot)
        rendered = perf_counter()
        expected = {p: normalized(stage/p) for p in FILES}
        if repeat:
            build(stage, snapshot)
            require(all(normalized(stage/p) == data for p, data in expected.items()),
                    "Repeated generation differs")
            print("Repeat render identical for all 25 outputs")
        print(f"Collection {ready-started:.3f}s | rendering and XML checks {rendered-ready:.3f}s")
        regression(stage)
        require(all(normalized(stage/p) == data for p, data in expected.items()), "Candidate changed")
        require(all(normalized(root/p) == data for p, data in initial.items()), "Working files changed")
        changes = [p for p in FILES if expected[p] != initial[p]]
        print(f"{len(changes)} changed files" + (" (dry run)" if dry_run else ""))
        if changes and not dry_run:
            install(root, stage, changes)
        return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Test without replacing any files")
    parser.add_argument("--verify-repeat", action="store_true", help="Render the same input twice")
    args = parser.parse_args()
    try:
        refresh(dry_run=args.dry_run, repeat=args.verify_repeat)
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
    except ValueError as error:
        # Only allow diagnostic messages written by this application.
        reason = str(error)
        if not re.fullmatch(r"[A-Za-z .-]{1,85}", reason):
            reason = "Invalid source or output"
        raise SystemExit("Validation stopped. " + reason) from None
    except Exception as error:
        raise SystemExit(f"Refresh stopped ({type(error).__name__}). Check the last step and staging area.") from None


if __name__ == "__main__":
    main()
