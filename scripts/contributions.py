"""Draws assets/contributions.svg: a clownfish eating a year of contributions.

Reads the public calendar on the GitHub profile, so it needs no token.
Usage: python3 scripts/contributions.py [username]
"""
import datetime as dt
import math
import re
import sys
import urllib.request
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else "shreyasvenadan"
OUT = Path(__file__).resolve().parent.parent / "assets" / "contributions.svg"
COLORS = ["#123a5e", "#23789a", "#35a2b1", "#7fd0d8", "#d3f5f0"]
STEP, CELL, LEFT, TOP = 17.6, 14, 35, 78
SWIM, REGROW = 88, 95  # percent of the loop: last bite, squares back
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"


def fetch():
    req = urllib.request.Request(
        f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "Mozilla/5.0"}
    )
    page = urllib.request.urlopen(req, timeout=30).read().decode()
    days = sorted(re.findall(r'data-date="([\d-]+)"[^>]*?data-level="(\d)"', page))
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    if len(days) < 300 or not total:
        sys.exit("GitHub's contribution page has changed; keeping the last graph.")
    return [(dt.date.fromisoformat(d), int(level)) for d, level in days], total[1]


def smooth(points, n=10):
    """Catmull-Rom curve through the points, as (x, y) samples, n per gap."""
    p = [points[0], *points, points[-1]]
    out = [points[0]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(1, n + 1):
            t = i / n
            out.append(tuple(
                0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t**2
                       + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3)
                for k in (0, 1)))
    return out


def draw(days, total):
    start = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)  # that week's Sunday
    cells, months, weeks = [], [], {}
    for day, level in days:
        week, row = divmod((day - start).days, 7)
        x, y = LEFT + week * STEP, TOP + row * STEP
        cells.append((x, y, level))
        if day.day == 1 and week < 52:
            months.append((x, day.strftime("%b").lower()))
        if level:
            weeks.setdefault(week, []).append((x, y))

    # One pass from left to right, alternating down and up within each week.
    meals = []
    for i, week in enumerate(sorted(weeks)):
        meals += weeks[week][:: -1 if i % 2 else 1]
    mid = TOP + 3 * STEP
    n, half = 10, CELL / 2
    route = smooth([(-50, mid), *((x + half, y + half) for x, y in meals), (1050, mid)], n)
    travelled = [0.0]
    for a, b in zip(route, route[1:]):
        travelled.append(travelled[-1] + math.dist(a, b))
    eaten_at = {m: travelled[(i + 1) * n] / travelled[-1] * SWIM for i, m in enumerate(meals)}

    squares, frames = "", ""
    for x, y, level in cells:
        box = f'x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="3"'
        squares += f'<rect {box} fill="{COLORS[0]}"/>'
        if level:
            k, at = f"c{len(frames.splitlines())}", eaten_at[(x, y)]
            squares += f'<rect {box} class="c" style="animation-name:{k}" fill="{COLORS[level]}"/>'
            frames += (f"@keyframes {k}{{0%,{at:.2f}%{{transform:scale(1);opacity:1}}"
                       f"{at + 0.5:.2f}%,{REGROW}%{{transform:scale(0);opacity:0}}100%{{transform:scale(1);opacity:1}}}}\n")

    seconds = round(8 + len(meals) * 0.22)
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in route)
    labels = "".join(f'<text x="{x:.1f}" y="{TOP - 10}" fill="#8fc0cc" font-size="12">{m}</text>' for x, m in months)
    ink = 'stroke="#120d0a" stroke-width="3.5" stroke-linejoin="round"'
    stripes = "".join(
        f'<path d="{d}" stroke="#120d0a" stroke-width="11" fill="none"/><path d="{d}" stroke="#fffaf0" stroke-width="6" fill="none"/>'
        for d in ("M18 -18Q10 0 18 18", "M-6 -19Q-14 0 -6 19", "M-27 -11Q-31 0 -27 11"))
    height = round(TOP + 7 * STEP + 24)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}" width="1000" height="{height}" role="img" aria-label="{total} contributions in the last year">
<style>
.fish{{display:none}}
@media (prefers-reduced-motion:no-preference){{
.c{{transform-box:fill-box;transform-origin:center;animation:{seconds}s linear infinite}}
.fish{{display:block;offset-path:path("{path}");offset-rotate:auto;animation:swim {seconds}s linear infinite}}
.tail{{transform-origin:-30px 0;animation:wag .35s ease-in-out infinite alternate}}
}}
@keyframes swim{{0%{{offset-distance:0%}}{SWIM}%,100%{{offset-distance:100%}}}}
@keyframes wag{{from{{transform:scaleX(.7) rotate(-9deg)}}to{{transform:scaleX(1.1) rotate(9deg)}}}}
{frames}</style>
<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#0d2d52"/><stop offset="1" stop-color="#07162c"/></linearGradient>
<clipPath id="card"><rect width="1000" height="{height}" rx="12"/></clipPath>
<rect x=".5" y=".5" width="999" height="{height - 1}" rx="12" fill="url(#water)" stroke="#2b6a8f"/>
<g font-family="{FONT}"><text x="{LEFT}" y="36" font-size="16.5"><tspan fill="#ffa066">contributions</tspan><tspan fill="#f4efe0" dx="14">{total} in the last year</tspan></text>{labels}</g>
{squares}
<g clip-path="url(#card)"><g class="fish"><g transform="scale(.62)"><path class="tail" d="M-32 0L-52 -16Q-46 0 -52 16Z" fill="#f47a2a" {ink}/><path d="M-10 -18Q0 -32 16 -18Z" fill="#f47a2a" {ink}/><ellipse rx="36" ry="20" fill="#f47a2a" {ink}/>{stripes}<circle cx="26" cy="-5" r="3.5" fill="#120d0a"/></g></g></g>
</svg>
"""


OUT.write_text(draw(*fetch()))
