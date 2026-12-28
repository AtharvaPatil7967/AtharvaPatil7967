"""Run from the repository root with python -m scripts.generate_contribution_svg."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from xml.etree import ElementTree as ET

from scripts.contribution_calendar import DARK, Calendar
from scripts.snake_pathfinding import plan, Route

OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "contributions"
STEP, LEFT, TOP = 18, 86, 107
EMERGE = 3.85
SPEED = 82  # viewBox units per second


def center(p):
    return LEFT + STEP*p[0], TOP + STEP*p[1]


def motion_path(route):
    """Round corners inside their own zero cell, starting midway along an edge."""
    points = list(map(center, route.points))

    def toward(a, b, distance):
        return tuple(x + (y-x)*distance//STEP for x, y in zip(a, b))

    def xy(p):
        return f"{p[0]} {p[1]}"

    if route.closed:
        start = toward(points[-1], points[0], STEP//2)
        previous = [points[-1]] + points[:-1]
        following = points[1:] + [points[0]]
    else:
        start = points[0]
        previous, following = points[:-2], points[2:]
        points = points[1:-1]
    commands = ["M" + xy(start)]
    for a, b, c in zip(previous, points, following):
        if a[0] != c[0] and a[1] != c[1]:
            commands.append(f"L{xy(toward(b,a,4))}Q{xy(b)} {xy(toward(b,c,4))}")
    commands.append("Z" if route.closed else "L" + xy(center(route.points[-1])))
    return "".join(commands)


def snake(calendar, route, palette):
    if not route.points:
        return "", ""
    path = motion_path(route)
    length = (len(route.points) - int(not route.closed))*STEP - path.count("Q")*1.507
    parts = min(11, int(length // 12))
    # Keep head and tail well apart even on the smallest possible square.
    gap = 6 / SPEED
    travel = length / SPEED
    duration = travel if route.closed else travel + parts*gap + .65
    occupied = [d for d in calendar.days if d.level]
    colors = []

    def nearby(p):
        if not occupied:
            return palette[3]
        closest = min(occupied, key=lambda d: abs(p[0]-d.point[0]) + abs(p[1]-d.point[1]))
        return palette[closest.level]

    for i, p in enumerate(route.points):
        color = nearby(p)
        if not colors or color != colors[-1][1]:
            if colors:
                colors.append((100*(i-0.9)/len(route.points), colors[-1][1]))
            colors.append((100*i/len(route.points), color))
    # Keep the local shade on the body, with a high-contrast spine outline.
    shades = "".join(f"{t:.3f}%{{fill:{color}}}" for t, color in colors)
    shades += f"{100-90/len(route.points):.3f}%{{fill:{colors[-1][1]}}}100%{{fill:{colors[0][1]}}}"
    if route.closed:
        movement = "from{offset-distance:0%;opacity:1}to{offset-distance:100%;opacity:1}"
    else:
        end = 100 * travel / duration
        movement = (f"0%{{offset-distance:0%;opacity:0}}{end*.16:.4f}%{{opacity:1}}"
                    f"{end*.84:.4f}%{{opacity:1}}{end:.4f}%,100%{{offset-distance:100%;opacity:0}}")
    css = f"""
@keyframes slither{{{movement}}}
@keyframes shade{{{shades}}}
@keyframes arrive{{from{{opacity:0}}to{{opacity:1}}}}
@media (prefers-reduced-motion:no-preference){{
 @supports (offset-path:path("M0 0L1 1")){{
  .snake{{display:inline;animation:arrive .4s {EMERGE}s both}}
  .segment{{offset-path:path("{path}");offset-anchor:0px 0px;offset-rotate:auto;
   animation:slither {duration:.5f}s linear infinite,shade {duration:.5f}s linear infinite;
   animation-delay:var(--lag)}}
 }}
}}"""
    body = ['<g class="snake" display="none" aria-hidden="true">']
    for i in reversed(range(parts)):
        # Start in motion with a prefilled tail on closed paths. In a tree,
        # each part emerges and disappears individually before resetting.
        lag = EMERGE + i*gap - (duration if route.closed else 0)
        body.append(f'<g class="segment" style="--lag:{lag:.5f}s">')
        if i:
            radius = 5.3 - 2*i/parts
            body.append(f'<circle r="{radius:.2f}" stroke="{palette[4]}" stroke-width="1.15"/>')
        else:
            eye = "#0d1117" if palette == DARK else "#ffffff"
            body.append(f'<ellipse rx="7" ry="6.4" fill="{palette[4]}"/>'
                        f'<g fill="{eye}"><circle cx="2.7" cy="-2.6" r="1.35"/>'
                        '<circle cx="2.7" cy="2.6" r="1.35"/></g>')
        body.append("</g>")
    return css, "".join(body) + "</g>"


def render(calendar: Calendar, route: Route, dark: bool, animated: bool):
    palette = DARK if dark else calendar.palette
    bg, ink, muted, line = (("#0D1117", "#e6edf3", "#a8b6c6", "#30363d") if dark else
                            ("#ffffff", "#1f2328", "#526170", "#d1d9e0"))
    width = max(690, LEFT + STEP*calendar.width + 21)
    right = width - 30
    start, end = calendar.days[0].date, calendar.days[-1].date
    total = f"{calendar.total:,} contributions"
    label = f"{total} · {start} — {end}"
    css = f"""
text{{font:17px Consolas,monospace;fill:{muted}}}
.title{{font:bold 26px system-ui,sans-serif;fill:{ink}}}
.prompt{{font:bold 26px monospace;fill:{palette[4]}}}
.snake{{display:none}}
@media(max-width:560px){{
 .title,.prompt{{font-size:36px}}
 .month,.weekday,.key,.dates{{font-size:28px}}
 .minor{{display:none}}
}}"""
    creature = ""
    if animated:
        extra, creature = snake(calendar, route, palette)
        css += """
@keyframes boot{
 from{opacity:0;transform:scale(.35);stroke-opacity:0}
 38%{stroke-opacity:.78}
 to{opacity:1;transform:scale(1);stroke-opacity:0}
}
@media (prefers-reduced-motion:no-preference){
 .day{stroke:var(--edge);stroke-opacity:0;transform-box:fill-box;transform-origin:center;
      animation:boot .43s cubic-bezier(.2,.72,.28,1) var(--delay) backwards}
}""" + extra
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 294" role="img">',
           f'<title>{label}</title>',
           '<desc>Sunday through Saturday, left to right by week. Green intensity indicates activity.</desc>',
           f'<style>svg{{--edge:{palette[4]}}}{css}</style>',
           f'<rect x=".5" y=".5" width="{width-1}" height="293" rx="16" fill="{bg}" stroke="{line}"/>',
           '<text class="prompt" x="26" y="44">&gt;_</text>',
           f'<text class="title" x="76" y="44">{total}</text>',
           f'<text class="dates" x="{right}" y="43" text-anchor="end">{start} — {end}</text>',
           f'<path stroke="{line}" d="M28 62H{right}M28 238H{right}"/>']
    for i, (x, name) in enumerate(calendar.months):
        if i+1 < len(calendar.months) and calendar.months[i+1][0] - x < 2:
            continue
        px = min(center((x, 0))[0]-7, right-40)
        kind = "month minor" if i % 2 == 0 else "month"
        svg.append(f'<text class="{kind}" x="{px}" y="90">{name}</text>')
    for y, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        svg.append(f'<text class="weekday" text-anchor="end" x="65" y="{TOP+STEP*y+6}">{name}</text>')
    if animated:
        svg.append(f'<g fill="{palette[0]}" opacity=".27">')
        for day in calendar.days:
            x, y = center(day.point)
            svg.append(f'<rect x="{x-7.5}" y="{y-7.5}" width="15" height="15" rx="3.5"/>')
        svg.append("</g>")
    for day in calendar.days:
        week, row = day.point
        if not row or day == calendar.days[0]:
            delay = .28 + 2.55 * week/max(1, calendar.width-1)
            svg.append(f'<g style="--delay:{delay:.3f}s">' if animated else "<g>")
        x, y = center(day.point)
        svg.append(f'<rect class="day" x="{x-7.5}" y="{y-7.5}" width="15" height="15" '
                   f'rx="3.5" fill="{palette[day.level]}"/>')
        if row == 6 or day == calendar.days[-1]:
            svg.append("</g>")
    svg += [creature, f'<text class="key" x="28" y="272">GitHub / {calendar.width} weeks</text>',
            f'<text class="key" x="{right-174}" y="272" text-anchor="end">Less</text>']
    for i, color in enumerate(palette):
        svg.append(f'<rect x="{right-160+i*20}" y="257" width="15" height="15" rx="3.5" fill="{color}"/>')
    svg.append(f'<text class="key" x="{right+9}" y="272" text-anchor="end">More</text>')
    return "\n".join(svg) + "\n</svg>\n"


def generate(calendar, output=OUTPUT):
    started = perf_counter()
    route = plan(calendar.empty)
    planned = perf_counter()
    print(f"{calendar.total} contributions, {len(calendar.days)} dates, {calendar.width} weeks, "
          f"{len(calendar.empty)} empty, route {len(route.points)}, closed={route.closed}")
    with TemporaryDirectory(dir=output) as folder:
        for dark in (True, False):
            for animated in (True, False):
                name = "contribution-" + ("" if animated else "static-") + ("dark" if dark else "light")
                data = render(calendar, route, dark, animated).encode()
                ET.fromstring(data)
                (Path(folder) / (name + ".svg")).write_bytes(data)
                print(name, len(data), "bytes")
        for path in Path(folder).glob("*.svg"):
            path.replace(output / path.name)
    print(f"Plan {planned-started:.4f}s, render/check/write {perf_counter()-planned:.4f}s")


if __name__ == "__main__":
    from scripts.update_profile import main
    main()
