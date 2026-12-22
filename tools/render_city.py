"""Draw "Taipei by contributions", the animated picture under "Tools & activity" in the profile READMEs.

    python tools/render_city.py [--data calendar.json] [--out dist] [--date 2026-12-22]

What the picture says. Buildings, windows and Taipei 101 come from the live GitHub contribution calendar:

    building        one month, the oldest on the left; a busier month stands taller
    window          one day, laid out like a wall calendar (Sunday first); lit if there were contributions that day,
                    brighter for GitHub's higher levels; the ringed window is the latest day, dashed ones are to come
    neon sign       a project whose repository was started that month (PROJECTS below)
    Taipei 101      its eight sections light up as each eighth of the year's contributions comes in; the colour is the
                    one the real tower wears on that weekday (red on Monday ... violet on Sunday)
    moon            tonight's phase
    metro map       the tools, one line per kind of work, all meeting at Git

Yuki, in cat form, hops over the roofs from month to month and the lights come on where she lands.

Without --data the calendar comes from the GitHub GraphQL API (token from $GITHUB_TOKEN, else `gh auth token`).
.github/workflows/yuki-contributions.yml runs this every day and publishes the files to the `output` branch:
taipei-{light,dark}.svg for the desktop column and taipei-narrow-{light,dark}.svg for phones.

Standard library only. SVGs inside a README may not run scripts or load anything, so the cat frames
(assets/readme/yuki-cat, from the sprite on niansia.com) and the fonts (assets/readme/fonts: ASCII subsets of the
variable fonts in tools/profile at one weight each, made with fontTools; licences there) are embedded. The unanimated
state is the finished, fully lit city, which is also what `prefers-reduced-motion` shows.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import math
import os
import random
import subprocess
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "readme"
LOGIN = "niansia"

# Month each repository was created on GitHub, for the neon signs. A space starts a new line; keep a line under nine letters.
# A sign only goes up if its building is tall enough, because height is reserved for the month's contributions.
PROJECTS = {"Chroma Recover": "2026-08", "Taiwan Exam": "2026-09", "LumiGrid": "2026-09", "Zerostel": "2026-10"}

# One metro line per kind of work. Every line starts at Git.
LINES = [
    ("Vision & ML", ["Python", "PyTorch", "OpenCV", "scikit-learn"]),
    ("Web & data", ["TypeScript", "React", "Node.js", "SQLite"]),
    ("Systems", ["C#", ".NET"]),
]

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

# Colours follow tools/readme_hero.html: paper, ink, accent and secondary are the banner's own.
THEMES = {
    "dark": {
        "paper": "#14132b", "ink": "#fff4fa", "accent": "#ff92bd", "secondary": "#ddd5fb", "muted": "#a9a2cf",
        "sky": [(0, "#0d0c22"), (.42, "#1b1846"), (.74, "#432a69"), (1, "#8a4a7c")],
        "hills": ["#2c2258", "#211b49"], "far": ["#32295f", "#292353"], "cloud": "#6a5aa8", "cloud_o": .22,
        "wall": ["#353069", "#3e3472", "#30336b", "#443870"], "edge": "#5a5196", "roof": "#4b4384", "prop": "#4a4282",
        "off": "#1a1839", "future": "#6a62a6", "lit": ["#d58d50", "#ffb259", "#ffd88a", "#fff6d8"], "glow": "#ffb760",
        "street": "#1c1a3a", "kerb": "#5a4c86", "dot": "#ff98d0", "dot_o": .12, "shop": "#ffce8a",
        "lines": ["#ff92bd", "#b3adff", "#8bd4b4"], "train": "#fff4fa", "hub_ink": "#14132b",
        "tower": "#2f5f78", "tower_edge": "#7fb9c4", "moon": "#fff1d6", "moon_dark": "#2b2757",
        "bark": "#7a5674", "bloom": ["#ffb3d2", "#ff92bd", "#ffd3e6"], "bloom_eye": "#c94f86",
        "bubble": "#fff4fa", "bubble_ink": "#3a2558", "star_o": 1, "tier": (.55, 1), "tglow": .34, "frame": "#3a3566",
    },
    "light": {
        "paper": "#fff8fb", "ink": "#29253e", "accent": "#d43d7c", "secondary": "#585070", "muted": "#736b8d",
        "sky": [(0, "#b4d9ff"), (.45, "#dbecff"), (.8, "#ffe6f1"), (1, "#ffdbe6")],
        "hills": ["#b3c1ea", "#c3cbf0"], "far": ["#cfcdf0", "#dcd7f3"], "cloud": "#ffffff", "cloud_o": .8,
        "wall": ["#ffffff", "#fff5fa", "#f8f5ff", "#fffaf4"], "edge": "#cfc4e4", "roof": "#d9cfec", "prop": "#c3b7df",
        "off": "#e2ddf0", "future": "#b9aed4", "lit": ["#f8b1cd", "#ee7eae", "#d43d7c", "#9a1c5a"], "glow": "#ff8fbe",
        "street": "#f3e9f4", "kerb": "#d9c8e0", "dot": "#d55288", "dot_o": .11, "shop": "#ffd9a6",
        "lines": ["#d43d7c", "#6a5cc4", "#2f7a63"], "train": "#ffffff", "hub_ink": "#ffffff",
        "tower": "#a9d3d6", "tower_edge": "#5d9aa3", "moon": "#ffffff", "moon_dark": "#c9e2ff",
        "bark": "#9a7486", "bloom": ["#ffb7d3", "#ff96bf", "#ffd6e6"], "bloom_eye": "#d43d7c",
        "bubble": "#29253e", "bubble_ink": "#fff8fb", "star_o": 0, "tier": (.12, .72), "tglow": .16, "frame": "#ecd9e6",
    },
}
# Taipei 101 wears one colour of the rainbow each evening, Monday to Sunday.
TOWER_DAYS = {
    "dark": ["#ff6f7d", "#ff9d57", "#ffdf6b", "#6fe3a1", "#69b6ff", "#8d8cff", "#d18cff"],
    "light": ["#e8485c", "#f07f2e", "#e3a91c", "#2fa76a", "#2f86dd", "#5a55d6", "#9a4fd0"],
}
CAT_TERMINAL = "M2 25V4q0-4 4-2l8 5h8l8-5q4-2 4 2v21q0 7-7 7H9q-7 0-7-7Z"   # the site's logo, as in the banner
OFF = ' opacity="0"'
HEART = "M0 3.2C-1.6 1.8-4 .1-4-2 -4-3.4-2.9-4.4-1.7-4.4-.9-4.4-.3-4-.0-3.4.3-4 .9-4.4 1.7-4.4 2.9-4.4 4-3.4 4-2 4 .1 1.6 1.8 0 3.2z"
# Middle of the paws of each frame in its 350x306 cell; frames are aligned on it so changing pose does not slide her.
PAWS = {"stand": 180, "leap": 176, "crouch": 200, "sit": 160, "happy": 188}
# Nunito 800 advances for chr(32)..chr(126), so pills and bubbles fit their text without measuring at run time.
ADV = [int(v) for v in (
    "279 260 481 600 600 954 745 256 382 382 454 600 260 440 260 331 600 600 600 600 600 600 600 600 600 600 260 260 600 600 600 "
    "468 952 753 695 684 774 605 570 742 780 297 372 688 573 876 753 796 664 796 696 641 632 743 727 1120 685 631 615 377 331 377 "
    "600 500 388 557 610 478 610 549 382 615 595 268 273 558 333 889 595 589 610 610 412 492 404 590 534 861 559 533 480 414 302 414 600").split()]


@dataclass
class Layout:
    """Everything that differs between the desktop and the phone picture."""
    w: int
    h: int
    streets: list[tuple[int, int, int]]          # (ground y, x of the first building, how many months)
    pitch: float; bw: float                      # building pitch and width
    wx: float; ww: float; wy: float; wh: float   # window pitch and size
    shop: float; grow: float                     # podium height, and how much the busiest month adds to it
    tower: tuple[float, float, float]            # Taipei 101: centre x, base y, scale
    moon: tuple[float, float, float]
    cat: float
    hud: tuple[int, int, int]                    # x, y, size of the number
    rows: list[int]                              # y of the metro lines
    hub: tuple[int, int]
    stations: list[int]
    narrow: bool


WIDE = Layout(w=846, h=502, streets=[(322, 33, 13)], pitch=60, bw=54, wx=7, ww=5.2, wy=12, wh=8.6, shop=24, grow=46,
              tower=(330, 322, 1), moon=(600, 58, 19), cat=80, hud=(28, 22, 56), rows=[375, 419, 463], hub=(48, 419),
              stations=[158, 288, 418, 548], narrow=False)
NARROW = Layout(w=340, h=666, streets=[(276, 6, 6), (474, 7, 7)], pitch=47, bw=42.4, wx=5.6, ww=4.2, wy=9.6, wh=7, shop=20, grow=40,
                tower=(313, 276, .74), moon=(238, 44, 12), cat=66, hud=(18, 18, 46), rows=[529, 577, 625], hub=(28, 577),
                stations=[92, 160, 228, 294], narrow=True)


# ---------------------------------------------------------------- small helpers

def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".") if "." in f"{v:.2f}" else f"{v}"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def width(s: str, size: float) -> float:
    return sum(ADV[ord(ch) - 32] if 32 <= ord(ch) < 127 else 600 for ch in s) * size / 1000


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def rect(x: float, y: float, w: float, h: float, fill: str, rx: float = 0, extra: str = "") -> str:
    round_ = f' rx="{f(rx)}"' if rx else ""
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{round_} fill="{fill}"{" " + extra if extra else ""}/>'


def text(x: float, y: float, s: str, size: float, fill: str, cls: str = "n", anchor: str = "", extra: str = "") -> str:
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{f(x)}" y="{f(y)}" class="{cls}" font-size="{f(size)}" fill="{fill}"{a}{" " + extra if extra else ""}>{esc(s)}</text>'


class Motion:
    """Collects @keyframes for one loop of `length` seconds; equal timelines share a rule."""

    def __init__(self, length: float) -> None:
        self.length = length
        self.rules: dict[str, str] = {}

    def add(self, stops: list[tuple[float, str]], timing: str = "linear") -> str:
        """stops: (seconds, "property:value[;animation-timing-function:...]"). Returns the class to put on the element."""
        out, last = [], -1.0
        for t, props in stops:
            p = min(100.0, max(0.0, t / self.length * 100))
            p = min(100.0, last + .01) if p <= last else p
            out.append(f"{p:.2f}".rstrip("0").rstrip(".") + "%{" + props + "}")
            last = p
        key = timing + "|" + "".join(out)
        return self.rules.setdefault(key, f"k{len(self.rules)}")

    def visible(self, start: float, end: float) -> str:
        """Shown only between start and end; hard cuts."""
        stops = [(0, "opacity:1" if start <= 0 else "opacity:0")]
        if start > 0:
            stops.append((start, "opacity:1"))
        if end < self.length:
            stops.append((end, "opacity:0"))
        return self.add(stops + [(self.length, stops[-1][1])], "step-end")

    def css(self) -> str:
        return "".join(f"@keyframes {name}{{{key.split('|', 1)[1]}}}.{name}{{animation:{name} {f(self.length)}s {key.split('|', 1)[0]} infinite}}"
                       for key, name in self.rules.items())


# ---------------------------------------------------------------- data

def calendar(login: str) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
    query = ('query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions '
             'weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}')
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "yuki-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def months_of(cal: dict) -> list[dict]:
    """The calendar regrouped into its last 13 months: every day keeps its place on a wall calendar."""
    days = {d["date"]: d for w in cal["weeks"] for d in w["contributionDays"]}
    keys = sorted({k[:7] for k in days})[-13:]
    last = max(days)
    out = []
    for key in keys:
        first = dt.date.fromisoformat(key + "-01")
        offset = (first.weekday() + 1) % 7           # Sunday first, like GitHub
        count = ((first.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - first).days
        cells = []
        for i in range(count):
            date = (first + dt.timedelta(days=i)).isoformat()
            d = days.get(date)
            cells.append({"date": date, "col": (offset + i) % 7, "row": (offset + i) // 7, "n": d["contributionCount"] if d else 0,
                          "level": (LEVELS.get(d["contributionLevel"], 1) or 1) if d and d["contributionCount"] else 0,
                          "state": "day" if d else "future" if date > last else "before"})
        out.append({"key": key, "name": first.strftime("%b"), "month": first.month, "cells": cells, "rows": cells[-1]["row"] + 1,
                    "total": sum(c["n"] for c in cells), "signs": [n for n, m in PROJECTS.items() if m == key]})
    return out


def facts(cal: dict) -> dict:
    days = sorted((d for w in cal["weeks"] for d in w["contributionDays"]), key=lambda d: d["date"])
    best = max(days, key=lambda d: d["contributionCount"])
    run = longest = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    return {"total": cal["totalContributions"], "active": sum(d["contributionCount"] > 0 for d in days), "best": best, "streak": longest, "latest": days[-1]}


# ---------------------------------------------------------------- scenery

def moon(x: float, y: float, r: float, c: dict, date: dt.date) -> str:
    """Tonight's phase, lit on the right while waxing (as seen from Taiwan)."""
    age = ((date - dt.date(2000, 1, 6)).days + .55) % 29.530588 / 29.530588
    k = math.cos(2 * math.pi * age)                  # 1 new, -1 full
    waxing = age < .5
    outer, inner = (1, 1 if k < 0 else 0) if waxing else (0, 0 if k < 0 else 1)
    lit = f"M{f(x)} {f(y - r)}A{f(r)} {f(r)} 0 0 {outer} {f(x)} {f(y + r)}A{f(abs(k) * r)} {f(r)} 0 0 {inner} {f(x)} {f(y - r)}Z"
    return (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r * 3)}" fill="url(#halo)"/><circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{c["moon_dark"]}"/>'
            f'<path d="{lit}" fill="{c["moon"]}"/>'
            + "".join(f'<circle cx="{f(x + a * r)}" cy="{f(y + b * r)}" r="{f(q * r)}" fill="{c["moon_dark"]}" opacity=".13"/>' for a, b, q in ((-.32, -.25, .24), (.3, .1, .16), (-.1, .45, .19))))


def hills(lay: Layout, base: float, height: float, colour: str, seed: int) -> str:
    rnd = random.Random(seed)
    n = 5 if lay.narrow else 9
    pts = [(lay.w * i / n, base - height * (.35 + .65 * rnd.random())) for i in range(n + 1)]
    d = f"M0 {f(base)}L{f(pts[0][0])} {f(pts[0][1])}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        m = (x0 + x1) / 2
        d += f"C{f(m)} {f(y0)} {f(m)} {f(y1)} {f(x1)} {f(y1)}"
    return f'<path d="{d}V{f(base)}Z" fill="{colour}"/>'


def far_city(lay: Layout, base: float, lo: float, hi: float, colour: str, seed: int) -> str:
    rnd = random.Random(seed)
    d, x = f"M0 {f(base)}", 0.0
    while x < lay.w:
        w, h = rnd.uniform(11, 26), rnd.uniform(lo, hi)
        d += f"V{f(base - h)}h{f(w)}"
        x += w
    return f'<path d="{d}V{f(base)}Z" fill="{colour}"/>'


def clouds(lay: Layout, c: dict) -> str:
    puff = lambda x, y, s: (f'<g transform="translate({f(x)} {f(y)}) scale({f(s)})"><path d="M-46 12a13 13 0 0 1 9-24 20 20 0 0 1 37-9 16 16 0 0 1 27 8 '
                            f'13 13 0 0 1 12 25Z" fill="{c["cloud"]}" opacity="{c["cloud_o"]}"/></g>')
    spots = [(70, 176, .7), (190, 128, .5)] if lay.narrow else [(432, 74, .95), (246, 176, .8), (560, 150, .6), (706, 104, .8)]
    return f'<g class="drift">{"".join(puff(*s) for s in spots)}</g>'


def tower(lay: Layout, c: dict, colour: str, mo: Motion, times: list[float], out_t: float) -> str:
    """Taipei 101. Eight flared sections over a tapering base, a crown and a spire."""
    cx, base, s = lay.tower
    glow = mo.add([(0, "opacity:1"), (out_t, "opacity:1"), (out_t + .7, "opacity:.2"), (times[0], "opacity:.2"), (times[7] + .3, "opacity:1"), (mo.length, "opacity:1")])
    o = [f'<ellipse cx="0" cy="-150" rx="92" ry="150" fill="url(#tglow)" class="{glow}"/>']
    o.append(f'<path d="M-25 0L-15-46H15L25 0Z" fill="{c["tower"]}" stroke="{c["tower_edge"]}" stroke-width=".8"/>')
    o.append("".join(f'<path d="M{f(-23 + i * 2.1)} {f(-i * 9.2 - 5)}H{f(23 - i * 2.1)}" stroke="{c["tower_edge"]}" stroke-width=".8" opacity=".55"/>' for i in range(5)))
    for i in range(8):
        y = -46 - i * 19
        shape = f"M-11.5 {y}L-15.5 {y - 16.5}H15.5L11.5 {y}Z"
        cls = mo.add([(0, "opacity:1"), (out_t + (7 - i) * .07, "opacity:1"), (out_t + .25 + (7 - i) * .07, "opacity:0"), (times[i], "opacity:0"), (times[i] + .3, "opacity:1"), (mo.length, "opacity:1")])
        o.append(f'<path d="{shape}" fill="{c["tower"]}"/><path d="{shape}" fill="url(#tier)" class="{cls}"/>'
                 f'<path d="M-17 {y - 16.5}H17M-5 {y - 1}L-6.6 {y - 15}M5 {y - 1}L6.6 {y - 15}M0 {y - 1}V{y - 15}" stroke="{c["tower_edge"]}" stroke-width="1" stroke-linecap="round" opacity=".85"/>'
                 f'<path d="M-15.5 {y - 16.5}h-2.4v-2.4M15.5 {y - 16.5}h2.4v-2.4" fill="none" stroke="{c["tower_edge"]}" stroke-width="1"/>')
    top = -46 - 8 * 19
    done = mo.add([(0, "opacity:1"), (out_t, "opacity:1"), (out_t + .2, "opacity:0"), (times[7], "opacity:0"), (times[7] + .3, "opacity:1"), (mo.length, "opacity:1")])
    o.append(f'<path d="M-9 {top}V{top - 11}H9V{top}ZM-5.5 {top - 11}V{top - 20}H5.5V{top - 11}Z" fill="{c["tower"]}" stroke="{c["tower_edge"]}" stroke-width=".8"/>'
             f'<path d="M-9 {top}V{top - 11}H9V{top}ZM-5.5 {top - 11}V{top - 20}H5.5V{top - 11}Z" fill="{colour}" opacity=".85" class="{done}"/>'
             f'<path d="M-1.6 {top - 20}L-.5 {top - 52}H.5L1.6 {top - 20}Z" fill="{c["tower_edge"]}"/><circle cy="{top - 53}" r="2" fill="{colour}" class="beacon"/>')
    return f'<g transform="translate({f(cx)} {f(base)}) scale({f(s)})">{"".join(o)}</g>'


def bursts(lay: Layout, c: dict, colour: str, mo: Motion) -> str:
    """Fireworks beside Taipei 101 when the year is complete: five-petal blossoms, unfolding and fading."""
    cx, base, s = lay.tower
    y = base - 250 * s
    spots = [(-66, 46, 1.0, .5, 0), (56, 22, 1.15, 1.2, 1), (-46, -2, .8, 2.0, 2), (74, 78, .85, 2.7, 0)]
    if lay.narrow:
        spots = [(-64, 40, 1.05, .5, 0), (-24, -6, .95, 1.2, 1), (-72, 92, .85, 2.0, 2)]
    tones = [c["bloom"][1], colour, c["lit"][2] if c["star_o"] else c["lines"][1]]
    out = []
    for dx, dy, size, t0, tone in spots:
        rays = "".join(f'<path d="M0-9Q3.6-20 0-27 -3.6-20 0-9Z" transform="rotate({a * 72})"/><path d="M0-14V-23" transform="rotate({a * 72 + 36})" stroke="{tones[tone]}" stroke-width="1.6" stroke-linecap="round"/>' for a in range(5))
        grow = mo.add([(0, "transform:scale(.05);opacity:0"), (t0, "transform:scale(.05);opacity:1;animation-timing-function:cubic-bezier(.1,.7,.3,1)"),
                       (t0 + .9, "transform:scale(1);opacity:1"), (t0 + 1.9, "transform:scale(1.12);opacity:0"), (mo.length, "transform:scale(1.12);opacity:0")])
        out.append(f'<g transform="translate({f(cx + dx * s)} {f(y + dy * s)}) scale({f(size * s)})"><g class="{grow}" fill="{tones[tone]}" opacity="0">{rays}</g></g>')
    return "".join(out)


def branch(lay: Layout, c: dict) -> tuple[str, str]:
    """The cherry branch from the banner, reaching in from the top right corner, and its falling petals."""
    rnd = random.Random(7)
    s = .62 if lay.narrow else 1
    limbs = [((6, 10), (-52, 6), (-104, 34)), ((-46, 13), (-74, 6), (-112, 6)), ((-14, 11), (-34, 34), (-36, 62))]
    if lay.narrow:
        limbs = limbs[:1] + [((-6, 10), (-20, 24), (-22, 42))]
    o = [f'<path d="M{a[0]} {a[1]}Q{b[0]} {b[1]} {e[0]} {e[1]}" fill="none" stroke="{c["bark"]}" stroke-width="{4.6 - i * 1.3:.1f}" stroke-linecap="round"/>' for i, (a, b, e) in enumerate(limbs)]
    for a, b, e in limbs:
        # blossoms gather towards the tip of each limb, in twos and threes, with bark showing between the clusters
        for t, count in ((.42, 1), (.7, 2), (1, 3)):
            x = (1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * e[0]
            y = (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * e[1]
            turn = rnd.uniform(0, 360)
            for k in range(count):
                q, rad = math.radians(turn + k * 360 / count), 0 if count == 1 else 7.5
                o.append(f'<use href="#fl{(k + count) % 3}" transform="translate({f(x + rad * math.cos(q))} {f(y + rad * math.sin(q))}) rotate({rnd.randrange(72)}) scale({rnd.uniform(.72, .98):.2f})"/>')
    tree = f'<g transform="translate({lay.w} 0) scale({s})">{"".join(o)}</g>'
    petals = []
    for i in range(4 if lay.narrow else 8):
        x, y = lay.w - rnd.uniform(6, 60 if lay.narrow else 130), rnd.uniform(6, 40) * s
        petals.append(f'<g transform="translate({f(x)} {f(y)})"><path d="M0-4Q4-1 0 5 -4-1 0-4Z" fill="{c["bloom"][i % 2]}" class="petal p{i % 4}" style="animation-delay:-{f(i * 2.7)}s"/></g>')
    return tree, "".join(petals)


# ---------------------------------------------------------------- buildings

def roof_props(month: int, bw: float, c: dict) -> str:
    """Rooftop clutter, one set per calendar month so a month keeps its look from year to year. Origin: left end of the roof."""
    p, e = c["prop"], c["edge"]
    tank = lambda x: f'<path d="M{f(x + 1.5)} 0V-4M{f(x + 8.5)} 0V-4" stroke="{p}" stroke-width="1.4"/><path d="M{f(x)}-4V-11Q{f(x + 5)}-14.5 {f(x + 10)}-11V-4Z" fill="{p}"/><path d="M{f(x)}-7.5h10" stroke="{e}" stroke-width=".8"/>'
    mast = lambda x: f'<path d="M{f(x)} 0V-17M{f(x - 3.5)}-12H{f(x + 3.5)}M{f(x - 2.2)}-8.5H{f(x + 2.2)}" stroke="{p}" stroke-width="1.3" stroke-linecap="round"/>'
    shed = lambda x: f'<path d="M{f(x)} 0V-9L{f(x + 14)}-12V0Z" fill="{p}"/><rect x="{f(x + 3)}" y="-7" width="4" height="7" fill="{e}"/>'
    dish = lambda x: f'<path d="M{f(x)} 0V-5M{f(x - 4)}-9.5a5.4 5.4 0 0 0 7.6 5.6Z" stroke="{p}" fill="{p}" stroke-width="1.3"/>'
    pots = lambda x: "".join(f'<path d="M{f(x + i * 6)} 0h4l.6-3.4h-5.2Z" fill="{p}"/><circle cx="{f(x + 2 + i * 6)}" cy="-6" r="3.1" fill="{c["lines"][2]}" opacity=".75"/>' for i in range(2))
    wash = lambda x: f'<path d="M{f(x)} 0V-10M{f(x + 15)} 0V-10M{f(x)}-9.5Q{f(x + 7.5)}-8 {f(x + 15)}-9.5" stroke="{p}" fill="none" stroke-width="1.1"/><path d="M{f(x + 3)}-8.8h4v5h-4ZM{f(x + 8.6)}-8.8h3.6v4h-3.6Z" fill="{c["bloom"][0]}" opacity=".8"/>'
    r = bw - 12
    sets = {1: tank(2) + mast(r + 6), 2: shed(1), 3: pots(3) + dish(r + 5), 4: wash(1) + tank(r), 5: mast(6) + shed(r - 4), 6: tank(3) + pots(r - 2),
            7: dish(8) + tank(r - 1), 8: shed(1) + mast(r + 7), 9: mast(5) + dish(r + 6), 10: pots(2) + mast(r + 7), 11: wash(r - 6), 12: tank(2) + dish(r + 6)}
    return sets[month]


def building(x: float, ground: float, m: dict, i: int, lay: Layout, c: dict, height: float, mo: Motion, on: dict, out_t: float) -> str:
    roof = ground - height
    top = roof + 9
    wall = c["wall"][m["month"] % 4]
    pad = (lay.bw - (7 * lay.wx - (lay.wx - lay.ww))) / 2
    o = [f'<g transform="translate({f(x)} {f(roof - 1)})">{roof_props(m["month"], lay.bw, c)}</g>',
         f'<path d="M{f(x)} {f(ground)}V{f(roof + 3)}q0-3 3-3H{f(x + lay.bw - 3)}q3 0 3 3V{f(ground)}Z" fill="{wall}" stroke="{c["edge"]}" stroke-width="1"/>',
         rect(x - 1.5, roof - 1.5, lay.bw + 3, 4, c["roof"], 1.5)]
    # the panes: one per day of the month
    dark, plan, lit, gone = [], [], [], []
    for cell in m["cells"]:
        px, py = x + pad + cell["col"] * lay.wx, top + cell["row"] * lay.wy
        pane = f"M{f(px)} {f(py)}h{f(lay.ww)}v{f(lay.wh)}h-{f(lay.ww)}Z"
        if cell["state"] == "day":
            dark.append(pane)
            if cell["level"]:
                a, lv = on[cell["date"]], cell["level"]
                cls = mo.add([(0, "opacity:1"), (out_t, "opacity:1"), (out_t + .2, "opacity:0"), (a, "opacity:0"), (a + .12, "opacity:1"), (mo.length, "opacity:1")])
                glow = rect(px - 1.8, py - 1.8, lay.ww + 3.6, lay.wh + 3.6, c["glow"], 2.4, f'opacity="{.12 + .1 * lv:.2f}"') if lv > 1 else ""
                lit.append(f'<g class="{cls}">{glow}{rect(px, py, lay.ww, lay.wh, c["lit"][lv - 1], .8)}</g>')
        else:
            (plan if cell["state"] == "future" else gone).append(pane)
    o.append(f'<path d="{"".join(dark)}" fill="{c["off"]}"/>')
    if gone:
        o.append(f'<path d="{"".join(gone)}" fill="{c["off"]}" opacity=".35"/>')
    if plan:
        o.append(f'<path d="{"".join(plan)}" fill="none" stroke="{c["future"]}" stroke-width=".7" stroke-dasharray="1.4 1.2"/>')
    o += lit
    # ground floor: awning and a lit doorway, neon signs of that month's releases above it
    sy = ground - 13
    first = top + m["rows"] * lay.wy + 3
    ledges = "".join(f"M{f(x + 4)} {f(first + k * 6)}H{f(x + lay.bw - 4)}" for k in range(int((sy - 4 - first) // 6 + 1)))
    if ledges:
        o.append(f'<path d="{ledges}" stroke="{c["edge"]}" stroke-width="1" opacity=".5"/>')
    stripe = lay.bw / 9
    tone = c["lines"][m["month"] % 3]
    o.append(rect(x + 4, sy + 4, lay.bw - 8, 9, c["shop"], 0, 'opacity=".5"') + f'<path d="M{f(x + lay.bw / 2)} {f(sy + 4)}v9" stroke="{wall}" stroke-width="1.6"/>'
             + "".join(f'<path d="M{f(x + k * stripe)} {f(sy)}h{f(stripe)}v3.6a{f(stripe / 2)} 2.4 0 0 1-{f(stripe)} 0Z" fill="{tone if k % 2 == 0 else c["paper"]}" opacity=".9"/>' for k in range(9)))
    size = 9.4 if lay.narrow else 11
    y = sy - 1 - sign_space(m, lay)
    k = 0
    for name in m["signs"]:
        colour = c["lines"][list(PROJECTS).index(name) % 3]
        words = name.split()
        wmax = max(width(w, size) for w in words) + 7
        h = len(words) * (size + 1) + 3
        o.append(rect(x + lay.bw / 2 - wmax / 2, y, wmax, h, c["paper"], 2.6, f'stroke="{colour}" stroke-width="1.1" class="neon n{k % 3}"')
                 + "".join(text(x + lay.bw / 2, y + (j + 1) * (size + 1) - .8, w, size, colour, anchor="middle") for j, w in enumerate(words)))
        y += h + 1.2
        k += 1
    return "".join(o)


def sign_space(m: dict, lay: Layout) -> float:
    size = 9.4 if lay.narrow else 11
    return sum(len(n.split()) * (size + 1) + 4.2 for n in m["signs"])


# ---------------------------------------------------------------- metro map

def metro(lay: Layout, c: dict, updated: str) -> str:
    hx, hy = lay.hub
    o, trains = [], []
    size = 12 if lay.narrow else 15
    for i, (name, stops) in enumerate(LINES):
        y, col = lay.rows[i], c["lines"][i]
        xs = lay.stations[:len(stops)]
        end = xs[-1] if lay.narrow else xs[-1] + 74
        jog = abs(y - hy)
        d = f"M{hx} {hy}H{end}" if not jog else f"M{hx} {hy}V{y + (24 if y < hy else -24)}L{hx + 24} {y}H{end}"
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>')
        length = (end - hx) if not jog else (jog - 24) + 24 * math.sqrt(2) + (end - hx - 24)
        lead = 0 if not jog else (jog - 24) + 24 * math.sqrt(2) - 24
        marks = [(lead + x - hx) / length for x in xs]
        # out and back, stopping at every station
        keys, points, t = [0.0], [0.0], 0.0
        path = [0.0] + marks + marks[-2::-1] + [0.0]
        for a, b in zip(path, path[1:]):
            t += .7 + abs(b - a) * length / 62
            keys.append(t); points.append(b)
            t += 1.1
            keys.append(t); points.append(b)
        dur = keys[-1]
        cars, gap = 3, 10.5
        body = "".join(rect(-(cars * gap) / 2 + k * gap, -4.6, gap - 1.2, 9.2, c["train"], 2.6, f'stroke="{col}" stroke-width="1.2"')
                       + rect(-(cars * gap) / 2 + k * gap + 2.2, -2.2, gap - 5.6, 3, col, .8) for k in range(cars))
        trains.append(f'<g class="train">{body}<animateMotion dur="{f(dur)}s" begin="-{f(i * 4.3)}s" repeatCount="indefinite" rotate="auto" calcMode="linear" '
                      f'keyTimes="{";".join(f"{k / dur:.4f}" for k in keys)}" keyPoints="{";".join(f"{p:.4f}" for p in points)}" path="{d}"/></g>')
        for x, stop in zip(xs, stops):
            o.append(f'<circle cx="{x}" cy="{y}" r="6.6" fill="{c["paper"]}" stroke="{col}" stroke-width="3"/>' + text(x, y + (21 if lay.narrow else 24), stop, size, c["ink"], anchor="middle"))
        if lay.narrow:
            o.append(text(xs[-1] + (28 if i < 2 else 9), y - 11, name, 11.5, col, anchor="end"))
        else:
            w = width(name, 14) + 24
            o.append(rect(end - 2, y - 13, w, 26, col, 13) + text(end - 2 + w / 2, y + 5, name, 14, c["hub_ink"], anchor="middle"))
    r = 15 if lay.narrow else 18
    hub = (f'<circle cx="{hx}" cy="{hy}" r="{r}" fill="{c["ink"]}" stroke="{c["paper"]}" stroke-width="3"/>'
           + text(hx, hy + (4.2 if lay.narrow else 5), "Git", 12 if lay.narrow else 14, c["paper"], anchor="middle"))
    # legend, in the space the short third line leaves
    scale = [c["off"]] + c["lit"]
    if lay.narrow:
        x, y = 206, lay.rows[2] - 8
        o.append("".join(rect(x + 26 + k * 10, y - 7, 6, 9, col, 1, f'stroke="{c["edge"]}" stroke-width=".7"' if k == 0 else "") for k, col in enumerate(scale)) + text(x + 20, y + 1.5, "less", 11, c["muted"], anchor="end") + text(x + 78, y + 1.5, "more", 11, c["muted"])
                 + text(x - 1, y + 18, "a window is a day", 11, c["muted"]) + text(x - 1, y + 32, updated, 11, c["muted"]))
    else:
        x, y = lay.w - 28, lay.rows[2] - 4
        left = x - width("more", 13) - 5 - 5 * 11
        o.append(text(x, y + 1, "more", 13, c["muted"], anchor="end") + "".join(rect(left + k * 11, y - 8, 6.6, 10.4, col, 1, f'stroke="{c["edge"]}" stroke-width=".7"' if k == 0 else "") for k, col in enumerate(scale))
                 + text(left - 8, y + 1, "one window is one day   less", 13, c["muted"], anchor="end") + text(x, y + 20, f"updated {updated}", 13, c["muted"], anchor="end"))
    return "".join(o) + "".join(trains) + hub


# ---------------------------------------------------------------- the picture

def city(cal: dict, theme: str, lay: Layout, today: dt.date) -> str:
    c = THEMES[theme]
    months, fact = months_of(cal), facts(cal)
    colour = TOWER_DAYS[theme][today.weekday()]
    n = len(months)
    peak = max(m["total"] for m in months) or 1

    # Where every building stands. On the phone the older months form the street behind.
    place, idx = [], 0
    counts = [k for _, _, k in lay.streets]
    if n < sum(counts):
        counts[0] -= sum(counts) - n
    for (ground, x0, _), k in zip(lay.streets, counts):
        for j in range(k):
            m = months[idx]
            # any contribution lifts a month above every quiet one; quiet months only differ by the look of the house
            extra = 10 + (lay.grow - 10) * math.sqrt(m["total"] / peak) if m["total"] else (m["month"] * 5 % 9)
            while m["signs"] and sign_space(m, lay) > extra:
                m["signs"].pop()
            place.append((x0 + j * lay.pitch, ground, 5 + 6 * lay.wy + lay.shop + extra))
            idx += 1

    # Timeline in seconds: the finished city, lights out, then the year again.
    HOLD, OUT = 12.0, 1.3
    active = [sum(1 for d in m["cells"] if d["level"]) for m in months]
    dwell = [.5 + .062 * a if a else .07 for a in active]     # she hurries past the dark months
    hop = .42
    squeeze = min(1.0, 13.5 / sum(dwell))
    t = HOLD + OUT + .3
    land, leave, on = [], [], {}
    for i, m in enumerate(months):
        t += hop
        land.append(t)
        lit = [d for d in m["cells"] if d["level"]]
        for j, d in enumerate(lit):
            on[d["date"]] = t + (dwell[i] - .3) * squeeze * (j + .3) / len(lit)
        t += dwell[i] * squeeze
        leave.append(t)
    L = round(leave[-1] + .2, 2)
    mo = Motion(L)

    # sky
    defs = ['<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">' + "".join(f'<stop offset="{o}" stop-color="{v}"/>' for o, v in c["sky"]) + "</linearGradient>",
            f'<radialGradient id="halo"><stop offset="0" stop-color="{c["moon"]}" stop-opacity=".35"/><stop offset="1" stop-color="{c["moon"]}" stop-opacity="0"/></radialGradient>',
            f'<radialGradient id="tglow"><stop offset="0" stop-color="{colour}" stop-opacity="{c["tglow"]}"/><stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>',
            f'<linearGradient id="tier" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{colour}" stop-opacity="{c["tier"][0]}"/><stop offset="1" stop-color="{colour}" stop-opacity="{c["tier"][1]}"/></linearGradient>',
            f'<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.4" fill="{c["dot"]}" opacity="{c["dot_o"]}"/></pattern>',
            f'<clipPath id="card"><rect width="{lay.w}" height="{lay.h}" rx="{16 if lay.narrow else 21}"/></clipPath>']
    for i, tone in enumerate(c["bloom"]):
        defs.append(f'<g id="fl{i}">' + "".join(f'<path d="M0 0Q-5.4-5-2.6-9.4L0-7.8 2.6-9.4Q5.4-5 0 0Z" fill="{tone}" transform="rotate({a * 72})"/>' for a in range(5)) + f'<circle r="1.7" fill="{c["bloom_eye"]}"/></g>')
    g0, gl = lay.streets[0][0], lay.streets[-1][0]
    rnd = random.Random(21)
    back = [rect(0, 0, lay.w, g0, "url(#sky)")]
    if c["star_o"]:
        spots = [(rnd.uniform(4, lay.w - 4), rnd.uniform(4, g0 * .55)) for _ in range(40 if lay.narrow else 84)]
        spots = [(sx, sy) for sx, sy in spots if sx > lay.hud[0] + 210 or sy > lay.hud[1] + lay.hud[2] + 44]
        back.append("".join(f'<circle cx="{f(sx)}" cy="{f(sy)}" r="{rnd.choice([.6, .7, .9, 1.2])}" fill="#fff" opacity="{rnd.uniform(.35, .9):.2f}"'
                            + (f' class="tw" style="animation-delay:-{rnd.uniform(0, 4):.1f}s"' if k % 5 == 0 else "") + "/>" for k, (sx, sy) in enumerate(spots)))
        sx, sy = (150, 104) if lay.narrow else (520, 26)
        back.append(f'<g transform="translate({sx} {sy}) rotate(154)"><path d="M0 0H46" stroke="#fff" stroke-width="1.6" stroke-linecap="round" class="shoot" opacity="0"/></g>')
    back += [moon(*lay.moon, c, today), clouds(lay, c), hills(lay, g0, g0 * .33, c["hills"][0], 3), hills(lay, g0, g0 * .22, c["hills"][1], 11)]
    back += [far_city(lay, g0, 34, 84, c["far"][0], 5), far_city(lay, g0, 18, 56, c["far"][1], 8)]

    # Taipei 101 counts eighths of the year's total
    total = sum(m["total"] for m in months)
    seen, times, k = 0, [], 0
    for m in months:
        for d in m["cells"]:
            if d["level"]:
                seen += d["n"]
                while k < 8 and seen >= total * (k + 1) / 8:
                    times.append(on[d["date"]]); k += 1
    times += [land[-1]] * (8 - len(times))
    back.append(tower(lay, c, colour, mo, times, HOLD + .1))
    if total:
        back.append(bursts(lay, c, colour, mo))

    # streets and buildings
    body, idx = [], 0
    for s, (ground, _, _) in enumerate(lay.streets):
        if s:   # the hillside between the two streets of the phone layout
            body.append(rect(0, lay.streets[s - 1][0] + 22, lay.w, ground - lay.streets[s - 1][0] - 22, c["far"][0]) + far_city(lay, ground, 70, 138, c["far"][1], 31))
        for _ in range(counts[s]):
            x, g, h = place[idx]
            body.append(building(x, g, months[idx], idx, lay, c, h, mo, on, HOLD + .1 + idx * .055))
            idx += 1
        body.append(rect(0, ground, lay.w, 22, c["street"]) + rect(0, ground, lay.w, 2, c["kerb"]))
        for q in range(idx - counts[s], idx):
            last = q == n - 1
            body.append(text(place[q][0] + lay.bw / 2, ground + 16, months[q]["name"], 12 if lay.narrow else 13.5, c["accent"] if last else c["muted"], "m", "middle"))

    # ring around the latest day
    cell = next(d for d in reversed(months[-1]["cells"]) if d["state"] == "day")
    x, g, h = place[-1]
    pad = (lay.bw - (7 * lay.wx - (lay.wx - lay.ww))) / 2
    body.append(f'<rect x="{f(x + pad + cell["col"] * lay.wx - 1.7)}" y="{f(g - h + 9 + cell["row"] * lay.wy - 1.7)}" width="{f(lay.ww + 3.4)}" height="{f(lay.wh + 3.4)}" rx="1.8" fill="none" stroke="{c["accent"]}" stroke-width="1.5" class="ring"/>')

    # underground
    body.append(rect(0, gl + 22, lay.w, lay.h - gl - 22, c["paper"]) + rect(0, gl + 22, lay.w, lay.h - gl - 22, "url(#dots)"))
    body.append(metro(lay, c, today.isoformat()))

    # headline: the number counts up with the lights
    hx, hy, hs = lay.hud
    ls = 13 if lay.narrow else 15
    steps, acc, prev = [(land[0] - .2, 0)], 0, HOLD + OUT * .6
    for i, m in enumerate(months):
        lit = [d for d in m["cells"] if d["level"]]
        chunk = max(1, math.ceil(len(lit) / 4))
        for j in range(0, len(lit), chunk):
            acc += sum(d["n"] for d in lit[j:j + chunk])
            steps.append((on[lit[min(j + chunk, len(lit)) - 1]["date"]], acc))
    steps[0] = (prev, 0)
    if fact["total"] != acc:
        steps.append((leave[-1], fact["total"]))
    ny = hy + ls + 13 + hs * .74
    digits = []
    for i, (t0, v) in enumerate(steps):
        t1 = steps[i + 1][0] if i + 1 < len(steps) else L
        if i == len(steps) - 1:      # the finished total is also the resting state
            cls = mo.add([(0, "opacity:1"), (prev, "opacity:0"), (t0, "opacity:1"), (L, "opacity:1")], "step-end")
            digits.append(f'<g class="{cls}">')
        else:
            digits.append(f'<g class="{mo.visible(t0, t1)}" opacity="0">')
        digits.append(f'<text x="{hx - 2}" y="{f(ny)}" class="d" font-size="{hs}" fill="{c["ink"]}">{v:,}<tspan fill="{c["accent"]}" class="cur">_</tspan></text></g>')
    hud = (f'<g transform="translate({hx} {hy}) scale({ls / 26:.3f})"><path d="{CAT_TERMINAL}" fill="{c["accent"]}"/><path d="m10 14 5 5-5 5m9 0h7" fill="none" stroke="{c["paper"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g>'
           + text(hx + ls * 1.75, hy + ls * .98, "a year over Taipei", ls, c["accent"], "m") + "".join(digits)
           + text(hx, ny + ls + 7, "contributions in the last year", ls - .5, c["secondary"]))

    # Yuki
    cw, ch = lay.cat, lay.cat * 306 / 350
    spots = [(x + lay.bw / 2, g - h - 1) for x, g, h in place]
    off_r, off_l = (lay.w + cw, spots[-1][1] - 20), (-cw, spots[0][1] + 6)
    t_go = HOLD + .15
    xs = [(0, spots[-1][0]), (t_go, spots[-1][0]), (t_go + .6, off_r[0]), (t_go + .62, off_l[0]), (land[0] - hop, off_l[0])]
    up, down = "animation-timing-function:cubic-bezier(.2,.65,.5,1)", "animation-timing-function:cubic-bezier(.5,0,.8,.35)"
    apex = lambda a, b: min(a, b) - (16 if lay.narrow else 20)
    ys = [(0, spots[-1][1], ""), (t_go, spots[-1][1], up), (t_go + .3, off_r[1] - 10, down), (t_go + .6, off_r[1], ""), (t_go + .62, off_l[1], ""), (land[0] - hop, off_l[1], up),
          (land[0] - hop / 2, apex(off_l[1], spots[0][1]), down)]
    airborne, flips = [(t_go, t_go + .62), (land[0] - hop, land[0])], [(0, 1)]
    for i, (px, py) in enumerate(spots):
        xs += [(land[i], px), (leave[i], px)]
        ys += [(land[i], py, "")]
        if i + 1 < n:
            qx, qy = spots[i + 1]
            ys += [(leave[i], py, up), (leave[i] + hop / 2, apex(py, qy), down)]
            airborne.append((leave[i], leave[i] + hop))
            if qx < px:
                flips += [(leave[i], -1), (leave[i] + hop, 1)]
    cx = mo.add([(a, f"transform:translateX({f(b)}px)") for a, b in xs] + [(L, f"transform:translateX({f(spots[-1][0])}px)")])
    cy = mo.add([(a, f"transform:translateY({f(b)}px)" + (";" + e if e else "")) for a, b, e in ys] + [(L, f"transform:translateY({f(spots[-1][1])}px)")])
    face = mo.add([(a, f"transform:scaleX({b})") for a, b in flips] + [(L, "transform:scaleX(1)")], "step-end")

    def pose(name: str, spans: list[tuple[float, float]], base: bool = False) -> str:
        stops = [(0.0, "opacity:1" if spans and spans[0][0] <= 0 else "opacity:0")]
        for a, b in spans:
            if a > 0:
                stops.append((a, "opacity:1"))
            stops.append((b, "opacity:0"))
        cls = mo.add(stops + [(L, stops[0][1])], "step-end")
        return f'<g class="{cls}"{"" if base else OFF}><use href="#cat-{name}"/></g>'

    crouches = [(leave[i] - .1, leave[i]) for i in range(n - 1) if dwell[i] * squeeze > .5] + [(t_go - .35, t_go)]
    crouches.sort()
    grounded, edge = [], sorted(airborne + crouches)
    for (_, a), (b, _) in zip(edge, edge[1:]):
        if a >= land[0] - .001 and b - a > .001:
            grounded.append((a, b))
    grounded.append((land[-1], L))
    poses = (pose("happy", [(0, HOLD * .5)], True) + pose("sit", [(HOLD * .5, t_go - .35)]) + pose("crouch", crouches)
             + pose("leap", sorted(airborne)) + pose("stand", grounded))
    end = spots[-1]
    cat = (f'<g class="{cx}" style="transform:translateX({f(end[0])}px)"><g class="{cy}" style="transform:translateY({f(end[1])}px)"><g class="{face}">'
           f'<g class="breathe">{poses}</g></g></g></g>')
    hearts = "".join(f'<path d="{HEART}" fill="{c["accent"]}" transform="translate({f(end[0] + dx)} {f(end[1] - ch - dy)}) scale({s})" opacity="0" class="{mo.add([(0, "opacity:0"), (a, "opacity:0"), (a + .2, "opacity:1"), (a + 2.2, "opacity:1"), (a + 2.6, "opacity:0"), (L, "opacity:0")])}"/>'
                     for dx, dy, s, a in (((-14, 6, 1.2, .5), (0, 13, 1.6, .8), (12, 4, 1.1, 1.1)) if lay.narrow else ((-2, 6, 1.3, .5), (14, 13, 1.7, .8), (25, 3, 1.1, 1.1))))

    # what she says while the city is lit
    best = fact["best"]
    day = lambda iso: f"{dt.date.fromisoformat(iso):%b} {int(iso[8:])}"
    says = [f"{fact['active']} window{'s' * (fact['active'] > 1)} lit, nya~" if fact["active"] else "quiet year, nya~"]
    if best["contributionCount"]:
        says.append(f"brightest: {day(best['date'])}, +{best['contributionCount']}")
    if fact["streak"] > 2:
        says.append(f"{fact['streak']} days in a row!")
    # named by date: the daily run is just after midnight in Taiwan, when GitHub's calendar still ends on the day before
    latest = fact["latest"]
    says.append(f"{day(latest['date'])}: " + (f"+{latest['contributionCount']}" if latest["contributionCount"] else "lights off, zzz"))
    fs = 12 if lay.narrow else 13.5
    bw, bh = max(width(s, fs) for s in says) + 24, fs + 13
    right = end[0] - cw * .43
    under = [g - h for x, g, h in place[-counts[-1]:] if x + lay.bw > right - bw and x < right]
    by = min([end[1] - ch * .72] + [r - 24 - bh for r in under])
    slot = (HOLD - .4) / len(says)
    bubble = f'<path d="M{f(right - 22)} {f(by + bh - 1)}L{f(right + 3)} {f(max(by + bh + 9, end[1] - ch * .62))}L{f(right - 9)} {f(by + bh - 1)}Z" fill="{c["bubble"]}"/>'
    for i, line in enumerate(says):
        w = width(line, fs) + 24
        bubble += (f'<g class="{mo.visible(i * slot, (i + 1) * slot)}"{"" if i == 0 else OFF}>{rect(right - w, by, w, bh, c["bubble"], bh / 2)}'
                   f'{text(right - w / 2, by + bh / 2 + fs * .35, line, fs, c["bubble_ink"], anchor="middle")}</g>')
    bubble = f'<g class="{mo.add([(0, "opacity:1"), (HOLD - .4, "opacity:1"), (HOLD - .2, "opacity:0"), (L - .05, "opacity:0"), (L, "opacity:1")])}">{bubble}</g>'

    tree, petals = branch(lay, c)
    defs += [f'<image id="cat-{name}" href="data:image/webp;base64,{b64(ASSETS / "yuki-cat" / (name + ".webp"))}" x="{f(-paws / 350 * cw)}" y="{f(-300 / 306 * ch)}" width="{f(cw)}" height="{f(ch)}"/>'
             for name, paws in PAWS.items()]
    fonts = "".join(f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{b64(ASSETS / 'fonts' / file)})}}" for name, file in
                    (("NunitoY", "nunito-800.woff2"), ("NunitoD", "nunito-950-digits.woff2"), ("JetY", "jetbrains-mono-700.woff2")))
    fall = f"translate(-{int(lay.w * .5)}px,{int(lay.streets[-1][0] * .8)}px)"
    style = (fonts + """
.n{font-family:NunitoY,Nunito,'Segoe UI',sans-serif;font-weight:800;white-space:pre}
.d{font-family:NunitoD,NunitoY,'Segoe UI',sans-serif;font-weight:900;letter-spacing:.5px}
.m{font-family:JetY,ui-monospace,Consolas,monospace;font-weight:700}
.cur{animation:blink 1.1s step-end infinite}@keyframes blink{50%{fill-opacity:0}}
.tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.1}}
.shoot{animation:shoot 11s linear infinite}@keyframes shoot{0%,60%{opacity:0;transform:translateX(0)}61%{opacity:.9}66%,100%{opacity:0;transform:translateX(150px)}}
.drift{animation:drift 60s ease-in-out infinite alternate}@keyframes drift{to{transform:translateX(26px)}}
.beacon,.ring{animation:pulse 1.9s ease-in-out infinite}@keyframes pulse{50%{opacity:.25}}
.neon{animation:neon 7s linear infinite}.n1{animation-delay:-2.3s}.n2{animation-delay:-4.6s}@keyframes neon{0%,91%,94%,97%,100%{stroke-opacity:1}92%,95%{stroke-opacity:.25}}
.breathe{animation:breathe 3.2s ease-in-out infinite}@keyframes breathe{50%{transform:scaleY(1.018)}}
""" + ("" if c["star_o"] else ".breathe{filter:drop-shadow(0 .6px .9px #6a5a9c88)}") + """
.petal{animation:fall 13s linear infinite}.p1{animation-duration:16s}.p2{animation-duration:11s}.p3{animation-duration:19s}
@keyframes fall{0%{opacity:0;transform:translate(0,0) rotate(0)}6%{opacity:.95}80%{opacity:.9}100%{opacity:0;transform:""" + fall + """ rotate(560deg)}}
""" + mo.css() + "\n@media (prefers-reduced-motion:reduce){*{animation:none!important}.train,.petal{display:none}}")
    label = f"Taipei drawn from {fact['total']} GitHub contributions by {LOGIN} in the last year: one building per month and one window per day, Yuki the white cat on the roofs and a metro map of tools below."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{lay.w}" height="{lay.h}" viewBox="0 0 {lay.w} {lay.h}" role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>'
            f'<defs>{"".join(defs)}</defs><style>{style}</style><g clip-path="url(#card)">{"".join(back)}{"".join(body)}{tree}{petals}{hud}{hearts}{cat}{bubble}</g>'
            f'<rect x=".5" y=".5" width="{lay.w - 1}" height="{lay.h - 1}" rx="{15.5 if lay.narrow else 20.5}" fill="none" stroke="{c["frame"]}"/></svg>')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help="contribution calendar JSON (the GraphQL contributionCalendar object or a full response)")
    ap.add_argument("--out", help="output folder (default: dist)")
    ap.add_argument("--login", default=LOGIN)
    ap.add_argument("--date", help="draw as of this day (default: today in Taiwan)")
    a = ap.parse_args()
    if a.data:
        raw = json.loads(Path(a.data).read_text(encoding="utf-8"))
        cal = raw.get("data", {}).get("user", {}).get("contributionsCollection", {}).get("contributionCalendar", raw)
    else:
        cal = calendar(a.login)
    today = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
    out = Path(a.out or ROOT / "dist")
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        for lay, size in ((WIDE, ""), (NARROW, "narrow-")):
            p = out / f"taipei-{size}{theme}.svg"
            p.write_text(city(cal, theme, lay, today), encoding="utf-8", newline="\n")
            print("wrote", p, f"{p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
