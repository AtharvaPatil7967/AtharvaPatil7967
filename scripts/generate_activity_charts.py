"""Small, script-free dashboard panels in GitHub's native SVG image format."""
from html import escape
from math import ceil, floor, log10, pi

from scripts.calculate_statistics import distribution, monthly, recent, weekdays

MONTH = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WEEK = "Mon Tue Wed Thu Fri Sat Sun".split()
ICONS = {
    "pulse": "M2 12h5l3-9 5 18 3-9h4",
    "bolt": "M14 2 4 14h7l-1 8 10-13h-7z",
    "peak": "M2 20 9 7l4 6 3-5 6 12zM9 7V2h6l-2 2 2 2H9",
    "days": "M3 5h18v16H3zM7 3v4M17 3v4M3 10h18M8 15l3 3 5-5",
    "star": "M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z",
    "avg": "M3 20h18M5 16V9m7 7V4m7 12v-5",
    "code": "M7 6l-6 6 6 6M17 6l6 6-6 6M14 3l-4 18",
    "ring": "M12 2a10 10 0 1 0 10 10H12zM15 2v7h7a10 10 0 0 0-7-7z",
}


def stamp(d, year=False):
    return f"{d.day} {MONTH[d.month-1]}" + (f" {d.year}" if year else "")


def period(days):
    return stamp(days[0][0], True) + " – " + stamp(days[-1][0], True)


def compact(n):
    for divisor, unit in ((10**12, "T"), (10**9, "B"), (10**6, "M"), (1000, "k")):
        if n >= divisor * 10:
            return f"{n/divisor:.1f}{unit}"
    return str(n)


class Panel:
    def __init__(self, dark, height, title, description, icon, color, subtitle="", mobile=False):
        if dark:
            self.bg, self.card, self.line = "#0D1117", "#161B22", "#303944"
            self.ink, self.dim = "#F0F6FC", "#AAB8C8"
            self.colors = ["#39D353", "#58A6FF", "#A78BFA", "#14B8A6", "#F2B76B", "#9BAABA"]
        else:
            self.bg, self.card, self.line = "#FFFFFF", "#F4F7FB", "#D4DDE6"
            self.ink, self.dim = "#182330", "#46576A"
            self.colors = ["#147C33", "#0969DA", "#7248C4", "#087D73", "#AA5A0A", "#576C80"]
        self.green, self.blue, self.violet, self.teal = self.colors[:4]
        self.width = 500 if mobile else 800
        self.mobile = mobile
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {height}" '
            'role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            '<style>text{font-family:system-ui,sans-serif;font-variant-numeric:tabular-nums}</style>',
            f'<rect x=".75" y=".75" width="{self.width-1.5}" height="{height-1.5}" rx="20" '
            f'fill="{self.bg}" stroke="{self.line}" stroke-width="1.5"/>']
        self.icon(icon, 27, 24, self.colors[color])
        self.text(67, 46, title, 28, weight=650)
        if subtitle:
            if mobile:
                self.text(28, 79, subtitle, 21, self.dim)
            else:
                self.text(772, 45, subtitle, 20, self.dim, "end")

    def text(self, x, y, label, size=20, color=None, anchor="start", weight=450, cls=""):
        self.parts.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
                          f'class="{cls}" fill="{color or self.ink}" text-anchor="{anchor}">'
                          f'{escape(str(label))}</text>')

    def icon(self, name, x, y, color):
        self.parts.append(f'<path d="{ICONS[name]}" transform="translate({x} {y})" '
                          f'fill="none" stroke="{color}" stroke-width="2.2" '
                          'stroke-linecap="round" stroke-linejoin="round"/>')

    def rect(self, x, y, w, h, color, r=0):
        self.parts.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
                          f'rx="{r}" fill="{color}"/>')

    def path(self, d, color, thick=1.5):
        self.parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{thick}" '
                          'stroke-linejoin="round" stroke-linecap="round"/>')

    def finish(self):
        return "\n".join(self.parts) + "\n</svg>\n"


def overview(snapshot, m, dark, mobile=False):
    p, days = snapshot.portfolio, snapshot.days
    peak = f"Peak · {stamp(m.best[0])}" if m.best else "Peak day"
    rows = [
        ("Contributions", m.total, "pulse", 0), ("Current streak", m.current, "bolt", 1),
        ("Longest streak", m.longest, "peak", 2), ("Active days", m.active, "days", 3),
        (peak, m.best[1] if m.best else 0, "star", 0), ("Daily average", round(m.daily, 2), "avg", 1)]
    public = [("Repos", p.repositories), ("Stars", p.stars), ("Forks", p.forks),
              ("PRs", p.prs), ("Issues", p.issues)]
    desc = (f"Public calendar, {period(days)}. Streaks in days. " +
            ". ".join(f"{k} {v}" for k, v, *_ in rows) +
            f". Average per active day {m.per_active:.2f}. Owned public repositories and public "
            "authorship at retrieval. " + ". ".join(f"{k} {v}" for k, v in public))
    panel = Panel(dark, 700 if mobile else 472, "Public activity", desc, "pulse", 0, period(days), mobile)
    for i, (label, value, icon, tone) in enumerate(rows):
        cols = 2 if mobile else 3
        w = 226 if mobile else 244
        x = (19 if mobile else 24)+(w+10)*(i % cols)
        y = (102 if mobile else 70)+116*(i//cols)
        panel.rect(x, y, w, 106, panel.card, 12)
        panel.icon(icon, x+15, y+14, panel.colors[tone])
        panel.text(x+48, y+34, label, 21, panel.dim, cls="small")
        v = f"{value:.2f}" if i == 5 and value < 1000 else compact(value)
        panel.text(x+16, y+87, v, 43, panel.colors[tone] if i == 0 else panel.ink, weight=660)
        if i in (1, 2):
            panel.text(x+w-20, y+85, "day" if value == 1 else "days", 20, panel.dim, "end")
    panel.text(30, 480 if mobile else 342, "Owned public repositories", 23, panel.blue, weight=620)
    if mobile:
        panel.text(30, 600, "Authored publicly", 23, panel.violet, weight=620)
        panel.path("M30 563H470", panel.line)
    else:
        panel.text(501, 342, "Authored publicly", 23, panel.violet, weight=620)
        panel.path("M474 321V446", panel.line)
    for i, (key, value) in enumerate(public):
        if mobile:
            x, y = (30, 178, 340, 30, 253)[i], (534 if i < 3 else 657)
            panel.text(x, y, compact(value), 33, weight=660)
            panel.text(x+43, y, key, 21, panel.dim)
            continue
        x = (95, 242, 391, 558, 705)[i]
        panel.text(x, 399, compact(value), 39, anchor="middle", weight=660)
        panel.text(x, 436, key, 22, panel.dim, "middle", cls="small")
    return panel.finish()


def axes(p, high):
    magnitude = 10 ** max(0, floor(log10(max(1, high/3))))
    step = max(1, ceil(high/3/magnitude) * magnitude)
    for i in range(4):
        y = (270 if p.mobile else 230)-i*48
        p.path(f"M72 {y}H{p.width-30}", p.line if i else p.dim)
        p.text(59, y+7, compact(step*i), 18, p.dim, "end", cls="tick")
    return 48/step


def month_chart(days, dark, mobile=False):
    values = monthly(days)
    high = max(values.values())
    desc = period(days) + ". Contributions by month, including partial endpoints. " + ", ".join(
        f"{MONTH[d.month-1]} {d.year} {v}" for d, v in values.items())
    p = Panel(dark, 346 if mobile else 306, "Monthly contributions", desc, "avg", 0, period(days), mobile)
    scale = axes(p, high)
    gap = (p.width-104)/len(values)
    base = 270 if mobile else 230
    w = 21 if mobile else 30
    for i, (d, n) in enumerate(values.items()):
        x, height = 73+(i+.5)*gap, n*scale
        color = p.green if n == high else p.blue
        if n:
            p.rect(x-w/2, base-height, w, height, color, min(5, height/2))
            p.text(x, base-10-height, compact(n), (16 if mobile else 19) if n < 1000 else 12,
                   color, "middle", 650, "tick" if n < 1000 else "")
        else:
            p.text(x, base-12, "0", 17, p.dim, "middle", cls="tick")
        if mobile:
            p.text(x, base+28+(i%2)*24, MONTH[d.month-1], 18, p.dim, "middle")
        else:
            p.text(x, base+32, MONTH[d.month-1], 19, p.dim, "middle")
            if i == 0 or d.month == 1:
                p.text(x, base+58, f"’{d.year % 100:02}", 18, p.dim, "middle")
    return p.finish()


def recent_chart(days, dark, mobile=False):
    window = recent(days)
    desc = period(window) + ". Daily contributions, hollow points mark zero. " + ", ".join(
        f"{stamp(d)} {n}" for d, n in window)
    p = Panel(dark, 327 if mobile else 287, f"Last {len(window)} days", desc, "pulse", 1,
              f"{sum(n for _, n in window)} contributions", mobile)
    scale = axes(p, max(v for _, v in window))
    base = 270 if mobile else 230
    points = [(76+(p.width-111)*i/max(1, len(window)-1), base-n*scale) for i, (_, n) in enumerate(window)]
    line = "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in points)
    p.parts.append(f'<defs><linearGradient id="area" x2="0" y2="1">'
                   f'<stop stop-color="{p.blue}" stop-opacity=".46"/>'
                   f'<stop offset="1" stop-color="{p.blue}" stop-opacity=".04"/></linearGradient></defs>'
                   f'<path d="{line}L{points[-1][0]} {base}H76Z" fill="url(#area)"/>')
    p.path(line, p.blue, 3)
    for i, ((x, y), (day, n)) in enumerate(zip(points, window)):
        p.parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{6 if n else 4.5}" '
                       f'fill="{p.blue if n else p.bg}" stroke="{p.blue}" stroke-width="2"/>')
        if n and (n < 10 or (not any(v for _, v in window[max(0, i-2):i])
                             and not any(v for _, v in window[i+1:i+3]))):
            # Keep a label away from the ascending edge of an adjacent spike.
            rising = i+1 < len(window) and window[i+1][1] > n
            p.text(x-9 if rising else x, y-14, compact(n), 18 if mobile else 20, p.blue, "middle", 650)
        ticks = (0, 10, 20, len(window)-1) if mobile else (0, 7, 14, 21, len(window)-1)
        if i in ticks:
            p.text(x, base+36, stamp(day), 19, p.dim, "end" if i == len(window)-1 else "middle")
    return p.finish()


def languages(portfolio, dark, mobile=False):
    rows = distribution(portfolio.languages)
    total = sum(portfolio.languages.values())
    desc = f"Share of {total:,} source bytes, not proficiency. " + ", ".join(
        f"{name} {n:,} bytes" for name, n in portfolio.languages.items())
    p = Panel(dark, 420 if mobile else 266, "Language mix", desc, "code", 2,
              f"Source bytes · {portfolio.counted} repos", mobile)
    if not rows:
        p.text(400, 148, "No language bytes reported", 24, p.dim, "middle")
    x = 28
    for i, (name, n, percent) in enumerate(rows):
        w = (p.width-56)*n/total
        p.rect(x, 103 if mobile else 78, w, 29, p.colors[i])
        x += w
        a, y = (28 if i % 2 == 0 else 420), 150+43*(i//2)
        if mobile:
            a, y = 28, 177+43*i
        p.rect(a, y-16, 15, 15, p.colors[i], 4)
        label = name if len(name) <= 19 else name[:18]+"…"
        p.text(a+28, y, label, 21, cls="small")
        share = f"{percent:.2f}%" if percent >= .01 else "<0.01%"
        p.text(472 if mobile else a+349, y, share, 22, p.ink, "end", 620, "small")
    return p.finish()


def consistency(days, m, dark, mobile=False):
    counts = weekdays([(d, int(n > 0)) for d, n in days])
    high = max(counts)
    desc = (f"{period(days)}. {m.active} active days and {m.inactive} inactive. "
            + ", ".join(f"{name} {n}" for name, n in zip(WEEK, counts)))
    p = Panel(dark, 542 if mobile else 355, "Consistency", desc, "ring", 3, period(days), mobile)
    if not mobile:
        p.text(142, 96, "Active share", 22, p.dim, "middle")
    length = 2*pi*72
    p.parts.append(f'<circle cx="142" cy="198" r="72" stroke="{p.line}" fill="none" stroke-width="16"/>'
                   f'<circle cx="142" cy="198" r="72" stroke="{p.teal}" fill="none" stroke-width="16" '
                   f'stroke-dasharray="{length*m.percent/100:.6f} {length:.6f}" transform="rotate(-90 142 198)"/>')
    p.text(142, 209, f"{m.percent:.1f}%", 32, anchor="middle", weight=660)
    if mobile:
        p.text(260, 165, f"{m.active} active days", 23, p.teal, weight=620)
        p.text(260, 203, f"{m.inactive} inactive days", 21, p.dim)
        p.text(260, 241, f"{len(days)} days in total", 21, p.dim)
        p.parts.append('<g transform="translate(-283 230)">')
    else:
        p.text(142, 324, f"{m.active} active", 22, p.teal, "middle", 600)
        p.path("M267 79V328", p.line)
    p.text(532, 96, "Active days by weekday", 22, p.dim, "middle")
    p.path("M304 254H765", p.line)
    for i, (name, n) in enumerate(zip(WEEK, counts)):
        x = 335 + 66*i
        h = 112*n/max(1, high)
        color = p.green if high and n == high else p.teal
        p.rect(x-17, 254-h, 34, h, color, 5)
        p.text(x, 242-h, n, 21, p.ink, "middle", 600, "small")
        p.text(x, 282, name, 19, p.dim, "middle", cls="tick")
    if mobile:
        p.parts.append("</g>")
    else:
        p.text(534, 325, f"{m.inactive} inactive   ·   {len(days)} calendar days", 21, p.dim, "middle")
    return p.finish()
