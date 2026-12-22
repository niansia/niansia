"""The animated contact terminal in the profile READMEs, drawn like the one on niansia.com.

    python tools/render_yuki_svgs.py [--out assets/readme]

It types a short "let's research together" note and mails it; Yuki, in cat form, sits on the window.
The picture under "Tools & activity" is tools/render_city.py.

Standard library only. The cat frames are the generated sprite from niansia.com (assets/readme/yuki-cat/,
exported from niansia.github.io assets/lab/yuki/cat/cat.webp); nothing here draws the character itself.
Writes a light and a dark file for <picture> with prefers-color-scheme.
"""
from __future__ import annotations

import argparse
import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "assets" / "readme" / "yuki-cat"
LOGIN = "niansia"
MONO = "'SFMono-Regular',ui-monospace,Menlo,Consolas,'Liberation Mono',monospace"

# niansia.com theme tokens (styles.scss :root and [data-theme='dark']).
THEMES = {
    "light": {"surface": "#fdfdff", "rail": "#f5f6fb", "ink": "#262938", "muted": "#626779", "accent": "#5854b8",
              "accent2": "#c9578b", "line": "#dce0ec", "wash": "#edecfb", "green": "#387b68",
              "cells": ["#ebedf5", "#d9d4fb", "#b3abf3", "#8a7fe0", "#5854b8"], "shadow": "#5854b81f"},
    "dark": {"surface": "#191b24", "rail": "#151720", "ink": "#e9eaf4", "muted": "#a4a9bd", "accent": "#b3adff",
             "accent2": "#ff9cc6", "line": "#343746", "wash": "#2c2946", "green": "#8bd4b4",
             "cells": ["#242633", "#3b3768", "#5a52a8", "#8c84e6", "#b3adff"], "shadow": "#00000066"},
}
DOTS = [("#ed998f", "#d8877e"), ("#ecd09c", "#d9bc88"), ("#a7ccba", "#90b5a3")]
HEART = "M0 3.2C-1.6 1.8-4 .1-4-2 -4-3.4-2.9-4.4-1.7-4.4-.9-4.4-.3-4-.0-3.4.3-4 .9-4.4 1.7-4.4 2.9-4.4 4-3.4 4-2 4 .1 1.6 1.8 0 3.2z"
# Throat point of each cat frame in its 350x306 cell (niansia.github.io yuki-cat.js WEAR): where a bite lands, and
# the point frames are aligned on so switching poses does not make her jump.
CHIN = {"walkA": (283, 170), "walkB": (283, 164), "leap": (287, 225), "happy": (251, 163), "sit": (227, 141), "stand": (274, 156)}
CW = 9.0   # character advance used for textLength, so typing steps land on character boundaries in any mono font


def frame(name: str) -> str:
    return "data:image/webp;base64," + base64.b64encode((CAT / f"{name}.webp").read_bytes()).decode()


def f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def kt(times: list[float], L: float) -> str:
    """keyTimes from seconds, clamped and strictly increasing (SMIL rejects ties)."""
    out, last = [], -1.0
    for t in times:
        k = min(1.0, max(0.0, t / L))
        if k <= last:
            k = min(1.0, last + 1e-4)
        out.append(k); last = k
    out[0], out[-1] = 0.0, 1.0
    return ";".join(f"{k:.4f}" for k in out)


def window(w: int, h: int, x: int, y: int, c: dict, title: str, right: str) -> str:
    dots = "".join(f'<circle cx="{x + 24 + i * 20}" cy="{y + 20}" r="6" fill="{a}" stroke="{b}"/>' for i, (a, b) in enumerate(DOTS))
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{c["surface"]}" stroke="{c["line"]}" filter="url(#sh)"/>'
            f'<path d="M{x} {y + 40}h{w}" stroke="{c["line"]}"/>{dots}'
            f'<text x="{x + 92}" y="{y + 25}" class="t" font-size="13" fill="{c["muted"]}">{esc(title)}</text>'
            f'<text x="{x + w - 22}" y="{y + 25}" class="t" font-size="12" fill="{c["muted"]}" text-anchor="end">{esc(right)}</text>')


def typed(cid: str, x: float, y: float, text: str, t0: float, t1: float, L: float, hide: float, size: int = 15, fill: str = "", cls: str = "t") -> tuple[str, str]:
    """A line typed character by character between t0 and t1 (seconds), shown until `hide`. Returns (defs, body)."""
    n = len(text)
    times = [0.0] + [t0 + (t1 - t0) * i / n for i in range(n + 1)] + [hide, L]
    widths = [0] + [CW * i for i in range(n + 1)] + [0, 0]
    clip = (f'<clipPath id="{cid}"><rect x="{f(x - 2)}" y="{f(y - size - 2)}" height="{size + 10}" width="0">'
            f'<animate attributeName="width" dur="{f(L)}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt(times, L)}" '
            f'values="{";".join(f(v + (4 if v else 0)) for v in widths)}"/></rect></clipPath>')
    body = (f'<text x="{f(x)}" y="{f(y)}" class="{cls}" font-size="{size}" fill="{fill}" clip-path="url(#{cid})" '
            f'textLength="{f(CW * n)}" lengthAdjust="spacingAndGlyphs">{esc(text)}</text>')
    return clip, body


def shown(t0: float, t1: float, L: float) -> str:
    """Discrete opacity: visible from t0 to t1 in every loop."""
    if t0 <= 0:
        return f'<animate attributeName="opacity" dur="{f(L)}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt([0, t1, L], L)}" values="1;0;0"/>'
    return f'<animate attributeName="opacity" dur="{f(L)}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt([0, t0, t1, L], L)}" values="0;1;0;0"/>'


def svg(w: int, h: int, c: dict, defs: str, body: str, label: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title><defs><filter id="sh" x="-5%" y="-10%" width="110%" height="130%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="{c["shadow"][:7]}" flood-opacity="{int(c["shadow"][7:], 16) / 255:.2f}"/></filter>{defs}</defs>'
            f'<style>.t{{font-family:{MONO};white-space:pre}}.walk{{animation:step .32s steps(1) infinite}}.walk.b{{animation-delay:-.16s}}'
            f'@keyframes step{{0%{{opacity:1}}50%{{opacity:0}}}}.cur{{animation:blink 1s steps(1) infinite}}@keyframes blink{{50%{{opacity:0}}}}'
            f'@media (prefers-reduced-motion:reduce){{.walk.b{{display:none}}}}</style>{body}</svg>')


# ---------------------------------------------------------------- contact

def contact(theme: str) -> str:
    c = THEMES[theme]
    W, H, top = 960, 384, 104
    L = 13.0
    lines = [
        ("  topics    AI safety · CV/VLM reasoning · trustworthy ML · reproducibility", c["ink"]),
        ("  together  read papers · reproduce results · design benchmarks · prototypes", c["ink"]),
        ("  promise   every mail gets read, nya", c["muted"]),
    ]
    defs, body = [], [window(W - 20, H - top - 12, 10, top, c, f"{LOGIN}@home: ~/contact", "say hello")]
    y = top + 82
    clip, line = typed("c1", 46, y, "cat collaborate.txt", .6, 1.6, L, L - .5, fill=c["ink"])
    defs.append(clip); body += [f'<text x="30" y="{y}" class="t" font-size="15" fill="{c["accent"]}">$</text>', line]
    for i, (text, col) in enumerate(lines):
        t0 = 2.0 + i * .25
        body.append(f'<text x="30" y="{y + 30 + i * 26}" class="t" font-size="14" fill="{col}" textLength="{f(len(text) * 8.4)}" lengthAdjust="spacingAndGlyphs">'
                    f'{shown(t0, L - .5, L)}{esc(text)}</text>')
    y2 = y + 30 + 3 * 26 + 14
    cmd = 'mail -s "let\'s research" niansia930202@gmail.com'
    clip, line = typed("c2", 46, y2, cmd, 3.6, 5.8, L, L - .5, fill=c["ink"])
    defs.append(clip); body += [f'<text x="30" y="{y2}" class="t" font-size="15" fill="{c["accent"]}">{shown(3.4, L - .5, L)}$</text>', line]
    # sending bar
    y3 = y2 + 28
    body.append(f'<g>{shown(6.0, L - .5, L)}<text x="30" y="{y3}" class="t" font-size="14" fill="{c["muted"]}">  sending</text>'
                f'<rect x="132" y="{y3 - 10}" width="300" height="8" rx="4" fill="{c["cells"][0]}"/>'
                f'<rect x="132" y="{y3 - 10}" width="0" height="8" rx="4" fill="{c["accent"]}"><animate attributeName="width" dur="{f(L)}s" repeatCount="indefinite" '
                f'keyTimes="{kt([0, 6.1, 7.4, L - .5, L], L)}" values="0;0;300;300;0"/></rect></g>')
    body.append(f'<text x="446" y="{y3}" class="t" font-size="14" fill="{c["green"]}">{shown(7.5, L - .5, L)}✓ delivered, talk soon (=^･ω･^=)</text>')
    # cursor parked after the last typed command until the mail is sent
    body.append(f'<rect class="cur" x="{f(46 + CW * len(cmd) + 3)}" y="{y2 - 13}" width="8" height="16" rx="1.5" fill="{c["accent"]}" opacity=".7">{shown(5.8, 7.5, L)}</rect>')
    # envelope flies from the bar to Yuki, who sits on the window's top edge
    cat_x, cat_y = W - 150, top + 1          # where her paws touch the frame
    CWd, CHd = 120, 104.9
    env = (f'<g opacity="0"><rect x="-13" y="-9" width="26" height="18" rx="3" fill="{c["surface"]}" stroke="{c["accent"]}" stroke-width="2"/>'
           f'<path d="M-12 -7 0 2 12 -7" fill="none" stroke="{c["accent"]}" stroke-width="2"/><path d="{HEART}" fill="{c["accent2"]}" transform="translate(0 3) scale(.7)"/>'
           f'<animate attributeName="opacity" dur="{f(L)}s" repeatCount="indefinite" keyTimes="{kt([0, 7.4, 7.5, 8.6, 8.8, L], L)}" values="0;0;1;1;0;0"/>'
           f'<animateMotion dur="{f(L)}s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="{kt([0, 7.45, 8.7, L], L)}" calcMode="spline" keySplines="0 0 1 1;.3 0 .2 1;0 0 1 1" '
           f'path="M440 {y3 - 6}C560 {y3 - 120} {cat_x - 120} {cat_y - 40} {cat_x - 30} {cat_y - 40}"/></g>')
    img = lambda name: f'<image href="{frame(name)}" x="{f(cat_x - CHIN[name][0] / 350 * CWd)}" y="{f(cat_y - 302 / 306 * CHd)}" width="{CWd}" height="{f(CHd)}"/>'
    body.append(f'<g>{shown(0, 8.7, L)}{img("sit")}</g><g>{shown(8.7, L, L)}{img("happy")}</g>{env}')
    for i, (dx, dy) in enumerate([(34, -74), (52, -92), (70, -70)]):
        body.append(f'<path d="{HEART}" fill="{c["accent2"]}" opacity="0" transform="translate({f(cat_x + dx)} {f(cat_y + dy)}) scale(1.6)">'
                    f'<animate attributeName="opacity" dur="{f(L)}s" repeatCount="indefinite" keyTimes="{kt([0, 8.8 + i * .18, 9.0 + i * .18, 11.6, 12.0, L], L)}" values="0;0;1;1;0;0"/></path>')
    label = "A terminal types a note inviting research collaboration and mails it; Yuki the cat sits on the window and cheers when it is delivered."
    return svg(W, H, c, "".join(defs), "".join(body), label)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="output folder", default=ROOT / "assets" / "readme", type=Path)
    out = ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        p = out / f"contact-terminal-{theme}.svg"
        p.write_text(contact(theme), encoding="utf-8")
        print("wrote", p, f"{p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
