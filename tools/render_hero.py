"""Draw the animated banner at the top of the profile READMEs.

    python tools/render_hero.py [--out assets/readme/hero]

Yuki sits at her desk above Taipei. A detector looks at the scene and names what it sees; then a perturbation passes over
it and every name changes although the picture does not. The labels and scores are not made up: tools/attack_hero.py ran
the attack on this very art and saved both readings, together with the perturbation shown while it passes.

Nothing here draws the character. Blinking and ear twitches are the art itself, warped (see blink and twitch); hair and
the sleeping cat are pieces of it that move a few pixels. SVGs inside a README may not run scripts or load anything, so
pictures and fonts are embedded. The unanimated state, also shown for `prefers-reduced-motion`, is the scene with the
detector's first reading.

Writes hero-{en,zh-TW,zh-CN}-{light,dark}.svg and the same with -narrow for phones. Needs Pillow, NumPy and OpenCV.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from render_city import ASSETS, ROOT, Motion, b64, esc, f
from render_city import width as latin

PROFILE = ROOT / "tools" / "profile"
SCENES = {"light": "day", "dark": "night"}
THEMES = {
    "light": {"paper": "#fff8fb", "ink": "#29253e", "accent": "#d43d7c", "soft": "#585070", "bloom": "#ffcfe2", "bloom_o": .44,
              "grid": "#d55288", "grid_o": .11, "good": "#ffffff", "good_ink": "#3d3466", "line": "#6a58c9", "edge": "#ffffff",
              "bad": "#d43d7c", "bad_ink": "#ffffff", "glow": "#9d8cff", "heat": .34, "frame": "#e9d6e4", "petal": ("#ffe3ee", "#ff9fc3")},
    "dark": {"paper": "#14132b", "ink": "#fff4fa", "accent": "#ff92bd", "soft": "#ddd5fb", "bloom": "#943874", "bloom_o": .31,
             "grid": "#ff98d0", "grid_o": .12, "good": "#f3eeff", "good_ink": "#2a2352", "line": "#f3eeff", "edge": "#14132b",
             "bad": "#ff92bd", "bad_ink": "#3a0f27", "glow": "#5f8dff", "heat": .5, "frame": "#2f2b52", "petal": ("#ffe0ec", "#f77fb0")},
}
# What the line above the name says, beat by beat, then the two subjects and what Yuki answers when she is called a cat.
WORDS = {
    "en": (["Hello, world!", "What does AI see?", "Now fool it.", "Same picture!"], ["AI security", "Computer vision"], "Meow?"),
    "zh-TW": (["Hello, world!", "AI 看到什麼？", "來騙騙它。", "圖根本沒變！"], ["AI 安全", "電腦視覺"], "喵？"),
    "zh-CN": (["Hello, world!", "AI 看到了什么？", "来骗骗它。", "图根本没变！"], ["AI 安全", "计算机视觉"], "喵？"),
}
CJK = {"en": "", "zh-TW": "'PingFang TC','Microsoft JhengHei','Noto Sans TC','Noto Sans CJK TC',", "zh-CN": "'PingFang SC','Microsoft YaHei','Noto Sans SC','Noto Sans CJK SC',"}

LOOP = 18.0
SAY = [(.3, 4.3), (4.5, 8.7), (8.9, 11.2), (11.7, 17.3)]   # when each line is on screen
SCAN, NOISE, CLEAR = (5.1, 6.8), (9.5, 11.3), 16.9        # the detector looks; the perturbation passes; labels go away
OFF = ' opacity="0"'


@dataclass
class Layout:
    w: int
    h: int
    k: float             # banner pixels per art pixel
    ox: float            # where the art's corner goes
    oy: float
    art: tuple[int, int, int, int]   # the part of the art that is visible
    art_w: int           # width it is stored at
    x: float             # left edge of the text
    line_y: float
    title_y: float
    subj_y: float
    title: float
    line: float
    subj: float
    tag: float           # size of the detector's labels
    chip_y: float
    r: float
    narrow: bool = False

    def at(self, x: float, y: float) -> tuple[float, float]:
        return self.ox + x * self.k, self.oy + y * self.k


WIDE = Layout(w=1280, h=500, k=.6, ox=320, oy=-6, art=(0, 0, 1600, 845), art_w=1600, x=80, line_y=151, title_y=271, subj_y=335,
              title=124, line=31, subj=27.5, tag=16, chip_y=446, r=30)
NARROW = Layout(w=640, h=668, k=.48, ox=-128, oy=240, art=(256, 0, 1600, 900), art_w=1040, x=36, line_y=70, title_y=179, subj_y=230,
                title=122, line=33, subj=30, tag=20, chip_y=64, r=26, narrow=True)


# ---------------------------------------------------------------- pieces of the art

def webp(im: np.ndarray, quality: int, size: tuple[int, int] | None = None) -> str:
    pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    if size:
        pic = pic.resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    pic.save(buf, "WEBP", quality=quality, method=6, alpha_quality=80)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def smooth(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# Both eyes, in art pixels: the upper edge of the upper lashes, their lower edge, and the lower lid.
EYES = [
    ([(876, 329), (879, 317), (883, 309), (888, 305), (896, 302), (904, 300), (912, 300), (920, 301), (928, 304), (934, 308), (938, 311)],
     [(876, 331), (881, 331), (886, 328), (890, 320), (896, 312), (903, 308), (910, 306), (917, 306), (924, 307), (931, 309), (938, 312)],
     [(876, 331), (883, 332), (890, 335), (897, 338), (905, 338.5), (913, 336), (920, 333), (928, 329), (934, 326), (938, 324)]),
    ([(989, 288), (992, 281), (996, 272), (1000, 266), (1006, 263), (1012, 260), (1020, 258), (1028, 257), (1036, 258), (1043, 261), (1049, 266), (1052, 269)],
     [(989, 290), (992, 288), (997, 280), (1001, 274), (1006, 271), (1012, 269), (1020, 267), (1028, 268), (1035, 269), (1041, 271), (1047, 275), (1052, 273)],
     [(989, 290), (993, 293), (998, 296), (1004, 297.5), (1010, 297.5), (1018, 296), (1026, 294.5), (1034, 292.5), (1041, 289), (1047, 283), (1052, 275)]),
]


def blink(art: np.ndarray, eye: tuple, b: float) -> tuple[np.ndarray, tuple[int, int]]:
    """The eye `b` of the way closed (1 = shut): the lashes slide down onto the lower lid and skin follows them."""
    S = 4
    x0, x1 = int(eye[0][0][0]) - 4, int(eye[0][-1][0]) + 5
    y0, y1 = int(min(p[1] for p in eye[0])) - 10, int(max(p[1] for p in eye[2])) + 10
    src = cv2.resize(art[y0:y1, x0:x1], None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    h, w = src.shape[:2]
    cols = np.arange(w) / S + x0
    up, low, lid = ((np.interp(cols, *zip(*curve)) - y0) * S for curve in eye)
    soft = np.ones(S * 7) / (S * 7)
    up, low, lid = (np.convolve(np.pad(c, len(soft) // 2, mode="edge"), soft, "same")[len(soft) // 2:len(soft) // 2 + w] for c in (up, low, lid))
    edge = smooth(np.minimum(cols - eye[0][0][0], eye[0][-1][0] - cols) / 7)     # 0 at the corners, which stay put
    thick = np.minimum(low - up, (2.6 + 3.6 * edge) * S)
    new_low = low + b * (lid - low)
    new_up = up + b * (lid - thick - up)
    ys = np.arange(h)[:, None].repeat(w, 1).astype(np.float32)
    # lashes: the old band mapped onto the new one
    t = (ys - new_up) / np.maximum(new_low - new_up, .5)
    lash = cv2.remap(src, np.arange(w)[None].repeat(h, 0).astype(np.float32), (up + t * (low - up)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # eyelid: from the skin above the lashes to the skin under the eye, both smoothed along the eye
    def skin(rows: np.ndarray) -> np.ndarray:
        got = np.stack([src[np.clip(rows + d * S, 0, h - 1).astype(int), np.arange(w)] for d in (-1, 0, 1)]).mean(0)
        pad = S * 12
        wide = np.pad(got, ((pad, pad), (0, 0)), mode="edge")
        med = np.stack([np.percentile(wide[i:i + 2 * pad + 1], 72, axis=0) for i in range(w)])
        return cv2.GaussianBlur(med[None], (0, 0), S * 4)[0]
    top, bottom = skin(up - 6 * S), skin(lid + 5 * S)
    v = np.clip((ys - up) / np.maximum(lid - up, 1), 0, 1)[..., None]
    fill = top * (1 - v) + bottom * v
    fill = fill * (1 - .05 * smooth((ys - new_up + 7 * S) / (7 * S)))[..., None]
    a_lash = np.clip((ys - new_up) / S + .5, 0, 1) * np.clip((new_low - ys) / S + .5, 0, 1)
    a_lid = smooth((ys - up + (1.5 + 4 * edge) * S) / (2.5 * S)) * np.clip((new_up - ys) / S + 1, 0, 1)
    out = src * (1 - a_lid[..., None]) + fill * a_lid[..., None]
    out = out * (1 - a_lash[..., None]) + lash * a_lash[..., None]
    alpha = np.clip(a_lid + a_lash, 0, 1)
    alpha = cv2.GaussianBlur(cv2.dilate(alpha.astype(np.float32), np.ones((S * 2, S * 2))), (0, 0), S * .7)
    rgba = np.dstack([out, alpha * 255])
    return cv2.resize(rgba, ((x1 - x0), (y1 - y0)), interpolation=cv2.INTER_AREA), (x0, y0)


# Ears: middle of the base, tip, half width.
EARS = [((836, 182), (727, 103), 52), ((1016, 128), (1052, 22), 50)]


def twitch(art: np.ndarray, ear: tuple, degrees: float) -> tuple[np.ndarray, tuple[int, int]]:
    """The ear bent by `degrees`, more towards its tip."""
    (px, py), (tx, ty), half = ear
    L = math.hypot(tx - px, ty - py)
    ux, uy = (tx - px) / L, (ty - py) / L
    m = 56
    x0, x1 = max(0, min(px, tx) - m), max(px, tx) + m
    y0, y1 = max(0, min(py, ty) - m), max(py, ty) + m // 2
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    along, across = (xs - px) * ux + (ys - py) * uy, np.abs((ys - py) * ux - (xs - px) * uy)
    weight = smooth(along / (L * .95)) * (1 - smooth((along - L - 8) / 34)) * (1 - smooth((across - half * .8) / 34))
    a = np.radians(-degrees) * weight
    mx = px + (xs - px) * np.cos(a) - (ys - py) * np.sin(a)
    my = py + (xs - px) * np.sin(a) + (ys - py) * np.cos(a)
    out = cv2.remap(art, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    alpha = np.clip(weight * 40, 0, 1) * 255
    return np.dstack([out, alpha]).astype(np.float32), (x0, y0)


def patch(art: np.ndarray, box: tuple[int, int, int, int], feather: tuple[int, int, int, int]) -> np.ndarray:
    """A piece of the art with soft edges (left, top, right, bottom)."""
    x0, y0, x1, y1 = box
    h, w = y1 - y0, x1 - x0
    xs, ys = np.arange(w), np.arange(h)
    def ramp(n: np.ndarray, size: int, a: int, b: int) -> np.ndarray:
        return (smooth((n + .5) / a) if a else 1) * (smooth((size - n - .5) / b) if b else 1)
    alpha = ramp(ys, h, feather[1], feather[3])[:, None] * ramp(xs, w, feather[0], feather[2])[None] * np.ones((h, w))
    return np.dstack([art[y0:y1, x0:x1].astype(np.float32), alpha * 255])


def lit_windows(art: np.ndarray, n: int) -> list[tuple[int, int, str]]:
    """Bright windows of the night skyline, with the wall colour next to each, to switch off for a while."""
    grey = cv2.cvtColor(art, cv2.COLOR_RGB2GRAY).astype(np.float32)
    zone = grey[385:492, 235:690].copy()
    zone[:, 240:300] = 0                                    # not Taipei 101
    found, rng = [], random.Random(7)
    spots = [(int(y), int(x)) for y, x in zip(*np.where((zone == cv2.dilate(zone, np.ones((9, 9)))) & (zone > 150)))]
    rng.shuffle(spots)
    for y, x in spots:
        if all(math.hypot(x - q, y - p) > 34 for p, q, _ in found):
            wall = np.percentile(art[385 + y - 6:385 + y + 7, 235 + x - 6:235 + x + 7].reshape(-1, 3), 22, axis=0)
            found.append((y, x, "#%02x%02x%02x" % tuple(int(v) for v in wall)))
        if len(found) == n:
            break
    return [(235 + x, 385 + y, colour) for y, x, colour in found]


class Art:
    """Everything cut from one scene, encoded once and shared by the languages."""

    def __init__(self, scene: str) -> None:
        self.rgb = np.array(Image.open(PROFILE / f"{scene}-1600.webp").convert("RGB"))
        reading = json.loads((PROFILE / f"{scene}-labels.json").read_text(encoding="utf-8"))
        self.labels, self.eps = reading["labels"], reading["eps"]
        self.noise = "data:image/webp;base64," + b64(PROFILE / f"{scene}-noise.webp")
        self.windows = lit_windows(self.rgb, 16) if scene == "night" else []
        self.lids = {name: [blink(self.rgb, eye, b) for eye in EYES] for name, b in (("half", .55), ("shut", 1.0))}
        self.ears = [[twitch(self.rgb, ear, s * d) for d in (4, 9)] for ear, s in zip(EARS, (1, -1))]
        self.base: dict[int, str] = {}

    def image(self, lay: Layout) -> str:
        if lay.art_w not in self.base:
            x0, y0, x1, y1 = lay.art
            size = None if lay.art_w == x1 - x0 else (lay.art_w, round((y1 - y0) * lay.art_w / (x1 - x0)))
            self.base[lay.art_w] = webp(self.rgb[y0:y1, x0:x1], 84, size)
        return self.base[lay.art_w]


# ---------------------------------------------------------------- the banner

def floor2(v: float) -> str:
    return f"{math.floor(v * 100 + 1e-6) / 100:.2f}"


def hero(art: Art, theme: str, lang: str, lay: Layout, title_path: tuple[str, float]) -> str:
    c, (lines, subjects, meow) = THEMES[theme], WORDS[lang]
    night = theme == "dark"
    mo = Motion(LOOP)
    k = lay.k
    rng = random.Random(3)
    place = f'transform="translate({f(lay.ox)},{f(lay.oy)}) scale({k})"'     # art coordinates
    q = .75 if lay.narrow else 1                                              # stored size of the cut pieces

    def piece(data: np.ndarray, x: float, y: float, quality: int = 80) -> str:
        h, w = data.shape[:2]
        size = None if q == 1 else (round(w * q), round(h * q))
        return f'<image href="{webp(data, quality, size)}" x="{f(x)}" y="{f(y)}" width="{w}" height="{h}" preserveAspectRatio="none"/>'

    # ---- the scene
    x0, y0, x1, y1 = lay.art
    scene = [f'<image href="{art.image(lay)}" x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" preserveAspectRatio="none"/>']
    if night:
        for i, (x, y, wall) in enumerate(art.windows):
            t = rng.uniform(0, LOOP - 5)
            scene.append(f'<rect x="{x - 3}" y="{y - 3}" width="7" height="7" rx="1" fill="{wall}" class="{mo.visible(t, t + rng.uniform(2, 5))}"{OFF}/>')
        scene.append('<circle class="beacon" cx="500" cy="209" r="9" fill="#ff5a6e" opacity=".55"/><circle class="beacon" cx="500" cy="209" r="3.4" fill="#ffd9dc"/>')
        for i in range(16):
            x, y = rng.uniform(250, 700), rng.uniform(8, 185)
            s = rng.uniform(1.4, 3.2)
            scene.append(f'<path class="tw" style="animation-delay:-{f(rng.uniform(0, 4))}s" d="M{f(x)} {f(y - 2.6 * s)}L{f(x + s * .5)} {f(y - s * .5)} {f(x + 2.6 * s)} {f(y)} {f(x + s * .5)} {f(y + s * .5)} {f(x)} {f(y + 2.6 * s)} {f(x - s * .5)} {f(y + s * .5)} {f(x - 2.6 * s)} {f(y)} {f(x - s * .5)} {f(y - s * .5)}Z" fill="#fff"/>')
        for i, (x, y) in enumerate(((690, 34), (470, 96))):
            scene.append(f'<g transform="translate({x},{y}) rotate(-33)"><g class="shoot s{i}"><path d="M0 0H96" stroke="url(#tail)" stroke-width="2.6" stroke-linecap="round"/><circle r="2.4" fill="#fff"/></g></g>')
    else:
        # A plane coming in to Songshan, the airport inside the city.
        scene.append('<g transform="translate(215,58) rotate(6)"><g class="plane"><path d="M-90 1H-14" stroke="url(#tail)" stroke-width="3" stroke-linecap="round"/><path d="M14 0Q13-2.6 8-2.8H-8L-14-9H-17L-14.5-2.6-16 0-14 1.6 8 2.6Q13 2.4 14 0ZM2 1-6 10H-9.500L-5 1Z" fill="#fff" stroke="#8fa9d6" stroke-width=".9"/></g></g>')

    # hair, cat: pieces that sway around a point
    for name, box, fe, (px, py) in (("hairL", (668, 262, 800, 486), (22, 26, 26, 26), (806, 236)), ("hairR", (1126, 186, 1240, 418), (24, 26, 22, 26), (1112, 170)),
                                    ("cat", (1272, 424, 1600, 612), (18, 16, 0, 10), (1450, 606))):
        scene.append(f'<g transform="translate({px},{py})"><g class="{name}">{piece(patch(art.rgb, box, fe), box[0] - px, box[1] - py)}</g></g>')

    # ears and eyes: short changes of picture
    def shown(spans: list[tuple[float, float]]) -> str:
        stops = [(0.0, "opacity:0")]
        for a, b in sorted(spans):
            stops += [(a, "opacity:1"), (b, "opacity:0")]
        return mo.add(stops + [(LOOP, "opacity:0")], "step-end")
    for side, beats in enumerate(((3.1, 11.75, 14.6), (3.35, 11.75, 7.9))):
        small, big = art.ears[side]
        for (data, (x, y)), spans in ((small, [(0, .07), (.17, .25), (.35, .43)]), (big, [(.07, .17), (.25, .35)])):
            scene.append(f'<g class="{shown([(t + a, t + b) for t in beats for a, b in spans])}"{OFF}>{piece(data, x, y)}</g>')
    winks = [1.7, 6.9, 11.95, 12.3, 15.6]
    for name, spans in (("half", [(0, .05), (.15, .21)]), ("shut", [(.05, .15)])):
        lids = "".join(piece(data, x, y, 88) for data, (x, y) in art.lids[name])
        scene.append(f'<g class="{shown([(t + a, t + b) for t in winks for a, b in spans])}"{OFF}>{lids}</g>')

    # the screen lights her up, pink once the picture has been tampered with; the prompt on the lid blinks; coffee steams
    pink = mo.add([(0, "opacity:0"), (NOISE[0], "opacity:0"), (NOISE[0] + .5, "opacity:1"), (CLEAR, "opacity:1"), (CLEAR + .6, "opacity:0"), (LOOP, "opacity:0")])
    scene.append(f'<ellipse class="lamp" cx="770" cy="650" rx="150" ry="190" fill="url(#lamp)" opacity=".5"/><g class="{pink}"{OFF}><ellipse cx="790" cy="640" rx="190" ry="220" fill="url(#lamp2)"/></g>')
    lid = "#%02x%02x%02x" % tuple(int(v) for v in np.median(art.rgb[630:637, 598:621].reshape(-1, 3), axis=0))
    scene.append(f'<rect class="cur" x="596" y="640" width="27" height="9" fill="{lid}"{OFF}/>')
    steam = ["M-22 0C-34-16-12-26-22-44S-14-66-20-78", "M2 0C14-18-10-30 2-50S-6-76 4-92", "M24 0C14-14 34-26 24-42S32-62 26-72"]
    scene.append('<g transform="translate(1276,652)" fill="none" stroke="#fff" stroke-linecap="round">' + "".join(
        f'<g class="steam" style="animation-delay:-{f(i * 1.7)}s"{OFF}><path d="{d}" stroke-width="11" opacity=".12"/><path d="{d}" stroke-width="5" opacity=".28"/></g>' for i, d in enumerate(steam)) + "</g>")

    # ---- petals from the tree: they drift, spin and turn their edge to us
    petals = []
    for i in range(9 if lay.narrow else 14):
        big = i % 6 == 0
        x, y = lay.at(rng.uniform(1040, 1640), rng.uniform(-60, 60))
        s = (1.5 if big else rng.uniform(.6, .95)) * (1.1 if lay.narrow else 1)
        dur = rng.uniform(9, 12) if big else rng.uniform(13, 21)
        petals.append(f'<g transform="translate({f(x)},{f(y)})"><g class="fall" style="animation-duration:{f(dur)}s;animation-delay:-{f(rng.uniform(0, dur))}s"{OFF}>'
                      f'<g class="flip" style="animation-delay:-{f(rng.uniform(0, 3))}s"><path transform="rotate({rng.randint(0, 180)}) scale({f(s)})" d="M0 9C-5.500 5-6.500-2-3.200-7.500L-.8-5.200 1.800-8.200C6-2.500 5.200 5 0 9Z" fill="url(#petal)"/></g></g></g>')

    # ---- what the detector says
    left, right = lay.at(300, 0)[0] - 20, lay.w + 30
    def passes(span: tuple[float, float], x: float) -> float:
        return span[0] + (span[1] - span[0]) * min(1, max(0, (x - left) / (right - left)))
    fs, pad = lay.tag, lay.tag * .5
    ph = fs * 1.56
    boxes = []
    for r in art.labels:
        bx0, by0 = lay.at(*r["box"][:2])
        bx1, by1 = lay.at(*r["box"][2:])
        if bx1 - bx0 < 30:      # the petal: give it some room
            bx0, by0, bx1, by1 = bx0 - 7, by0 - 7, bx1 + 7, by1 + 7
        inset = 9
        bx0, by0, bx1, by1 = max(inset, bx0), max(lay.oy + 10 if lay.narrow else inset, by0), min(lay.w - inset, bx1), min(lay.h - inset, by1)
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        seen, turned = passes(SCAN, cx), passes(NOISE, cx)
        arm = min(20, (bx1 - bx0) * .24, (by1 - by0) * .24)
        corners = "".join(f"M{f(x + dx * arm)} {f(y)}H{f(x)}V{f(y + dy * arm)}" for x, dx in ((bx0, 1), (bx1, -1)) for y, dy in ((by0, 1), (by1, -1)))
        def tag(label: str, score: str, fill: str, ink: str) -> str:
            tw = (len(label) + 1 + len(score)) * fs * .6 + pad * 2
            if r["before"] == "person" and lay.narrow:      # beside the ears, not over them
                tx, ty = bx0 - tw - 6, by0
            elif r["before"] in ("laptop", "person"):
                tx, ty = bx0 + 7, by0 + 7
            elif r["before"] == "cup":
                tx, ty = bx0 - (24 if lay.narrow else 0), by1 + 5
            elif r["before"] == "kite":
                tx, ty = bx1 - tw + (26 if lay.narrow else 0), by1 + 5
            else:
                tx, ty = min(bx0, lay.w - inset - tw), by0 - ph - 5
            return (f'<rect x="{f(tx)}" y="{f(ty)}" width="{f(tw)}" height="{f(ph)}" rx="{f(ph * .32)}" fill="{fill}" stroke="{c["line"] if fill == c["good"] else fill}" stroke-opacity=".35"/>'
                    f'<text x="{f(tx + pad)}" y="{f(ty + ph / 2 + fs * .35)}" class="m" font-size="{f(fs)}" fill="{ink}">{esc(label)}<tspan dx="{f(fs * .6)}" fill-opacity=".72">{score}</tspan></text>')
        def frame(colour: str, width: float) -> str:
            return f'<path d="{corners}" fill="none" stroke="{c["edge"]}" stroke-opacity=".6" stroke-width="{width + 2.4}" stroke-linecap="round"/><path d="{corners}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round"/>'
        b, a = r["before"], r["after"]
        mixed = "".join(rng.choice("#%&@$?!*+=") if ch != " " else ch for ch in max(a, b, key=len))
        pop = mo.add([(0, "transform:scale(1.12)"), (seen, "transform:scale(1.12)"), (seen + .22, "transform:scale(1)"), (LOOP, "transform:scale(1)")], "ease-out")
        hit = mo.add([(0, "transform:none"), (turned, "transform:none"), (turned + .05, "transform:translate(5px,-2px)"), (turned + .1, "transform:translate(-5px,1px)"), (turned + .16, "transform:translate(3px,2px)"), (turned + .24, "transform:none"), (LOOP, "transform:none")], "step-end")
        boxes.append(f'<g class="{hit}"><g transform="translate({f(cx)},{f(cy)})"><g class="{pop}"><g transform="translate({f(-cx)},{f(-cy)})">'
                     f'<g class="{mo.visible(seen, turned)}">{frame(c["line"], 2.6)}{tag(b, floor2(r["before_score"]), c["good"], c["good_ink"])}</g>'
                     f'<g class="{mo.visible(turned, turned + .2)}"{OFF}>{frame(c["bad"], 3)}{tag(mixed, "?.??", c["ink"], c["paper"])}</g>'
                     f'<g class="{mo.visible(turned + .2, CLEAR)}"{OFF}>{frame(c["bad"], 3)}{tag(a, floor2(r["after_score"]), c["bad"], c["bad_ink"])}</g></g></g></g></g>')

    top, tall = (lay.oy, lay.h - lay.oy) if lay.narrow else (0, lay.h)
    def across(span: tuple[float, float], a: float, b: float) -> str:
        return mo.add([(0, f"transform:translateX({f(a)}px)"), (span[0], f"transform:translateX({f(a)}px)"), (span[1], f"transform:translateX({f(b)}px)"), (LOOP, f"transform:translateX({f(b)}px)")])
    ray = f'<g class="{mo.visible(*SCAN)}"{OFF}><g class="{across(SCAN, left, right)}"><rect x="-120" y="{f(top)}" width="120" height="{f(tall)}" fill="url(#ray)"/><rect x="-2" y="{f(top)}" width="2.5" height="{f(tall)}" fill="{c["line"]}"/></g></g>'
    band = 120 if lay.narrow else 190
    noise = (f'<g class="{mo.visible(NOISE[0], NOISE[1] + .35)}"{OFF}><g class="{across((NOISE[0], NOISE[1] + .35), left - band, right)}"><g clip-path="url(#band)">'
             f'<g class="{across((NOISE[0], NOISE[1] + .35), band - left, -right)}"><image href="{art.noise}" {place} width="1600" height="900" preserveAspectRatio="none" style="image-rendering:pixelated" opacity=".6"/></g></g>'
             f'<path d="M0 {f(top)}v{f(tall)}M{band} {f(top)}v{f(tall)}" stroke="{c["bad"]}" stroke-width="2.5"/></g></g>')

    # Yuki has been called a cat
    mx, my = lay.at(1118, 118) if lay.narrow else lay.at(1112, 126)
    ms = 23 if lay.narrow else 21
    mw = (len(meow) * ms * (.62 if lang == "en" else 1)) + 26
    said = mo.add([(0, "opacity:0;transform:scale(.4)"), (12.0, "opacity:0;transform:scale(.4)"), (12.15, "opacity:1;transform:scale(1.1)"), (12.27, "opacity:1;transform:scale(1)"), (15.7, "opacity:1;transform:scale(1)"), (15.9, "opacity:0;transform:scale(.8)"), (LOOP, "opacity:0;transform:scale(.4)")])
    bubble = (f'<g transform="translate({f(mx)},{f(my)})"><g class="{said}"{OFF}><path d="M0 0 12-15 25-11Z" fill="{c["good"]}"/><rect x="6" y="{f(-12 - ms * 1.7)}" width="{f(mw)}" height="{f(ms * 1.7)}" rx="{f(ms * .85)}" fill="{c["good"]}"/>'
              f'<text x="{f(6 + mw / 2)}" y="{f(-12 - ms * .5)}" class="n" font-size="{ms}" text-anchor="middle" fill="{c["good_ink"]}">{esc(meow)}</text></g></g>')

    # ---- the words
    words = []
    ix, iy, iw = lay.x, lay.line_y - lay.line * 1.08, lay.line * 1.4
    words.append(f'<g transform="translate({f(ix)},{f(iy)}) scale({f(iw / 36)})"><path fill="{c["accent"]}" d="M2 25V4q0-4 4-2l8 5h8l8-5q4-2 4 2v21q0 7-7 7H9q-7 0-7-7Z"/><path d="m10 14 5 5-5 5m9 0h7" fill="none" stroke="{c["paper"]}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></g>')
    for n, (line, (t0, t1)) in enumerate(zip(lines, SAY)):
        x = ix + iw + lay.line * .42
        for i, ch in enumerate(line):
            wide = ord(ch) > 0x2e80
            step = lay.line * (1 if wide else .26 if ch == " " and n and lang != "en" else .6)
            if ch != " ":
                words.append(f'<text x="{f(x)}" y="{f(lay.line_y)}" class="{"n" if wide else "m"}" font-size="{f(lay.line)}" fill="{c["accent"]}"><tspan class="{mo.visible(t0 + i * (.1 if wide else .055), t1)}"{"" if n == 0 else OFF}>{esc(ch)}</tspan></text>')
            x += step
    path, advance = title_path
    s = lay.title / 1000
    name = f'<path d="{path}" transform="translate({f(lay.x - 7)},{f(lay.title_y)}) scale({s},{-s})"'
    end = lay.x - 7 + advance * s
    for dx, colour, spans in ((-5, "#4fd8ff", ((0, .1), (.18, .24), (1.3, 1.38))), (5, "#ff4f96", ((.04, .14), (.18, .28), (1.34, 1.42)))):
        words.append(f'<g class="{shown([(NOISE[0] + a, NOISE[0] + b) for a, b in spans])}"{OFF}><g transform="translate({dx},{2 if dx > 0 else -2})">{name} fill="{colour}"/></g></g>')
    words.append(f'{name} fill="{c["ink"]}"/><rect class="cur" x="{f(end + 9)}" y="{f(lay.title_y - lay.title * .105)}" width="{f(lay.title * .46)}" height="{f(lay.title * .105)}" rx="5" fill="{c["accent"]}"/>')
    # the subject at work lights up: vision while the detector looks, security during the attack
    x = lay.x
    for i, (word, span) in enumerate(zip(subjects, ((NOISE[0] - .6, CLEAR), (SCAN[0] - .6, NOISE[0] - .6)))):
        size = lay.subj
        length = latin(word, size) if lang == "en" else sum(size if ord(ch) > 0x2e80 else latin(ch, size) for ch in word)
        if i:
            r, y = size * .19, lay.subj_y - size * .33
            words.append(f'<path d="M{f(x + 17 - r)} {f(y - r)}l{f(2 * r)} {f(2 * r)}m0 {f(-2 * r)}l{f(-2 * r)} {f(2 * r)}" stroke="{c["accent"]}" stroke-width="{f(size * .11)}" stroke-linecap="round"/>')
            x += 34
        on = mo.add([(0, "opacity:0"), (span[0], "opacity:0"), (span[0] + .3, "opacity:1"), (span[1], "opacity:1"), (span[1] + .3, "opacity:0"), (LOOP, "opacity:0")])
        words.append(f'<text x="{f(x)}" y="{f(lay.subj_y)}" class="n" font-size="{f(size)}" fill="{c["soft"]}">{esc(word)}</text>'
                     f'<g class="{on}"{OFF}><text x="{f(x)}" y="{f(lay.subj_y)}" class="n" font-size="{f(size)}" fill="{c["accent"]}">{esc(word)}</text>'
                     f'<rect x="{f(x)}" y="{f(lay.subj_y + size * .34)}" width="{f(length)}" height="3.5" rx="1.75" fill="{c["accent"]}"/></g>')
        x += length

    # small print: which model, and how much was changed
    fs = 15 if lay.narrow else 16
    notes = ("Faster R-CNN", f"noise: {art.eps} at most") if lay.narrow else ("Faster R-CNN", f"Faster R-CNN + noise, {art.eps} at most")
    for text, span in zip(notes, ((SCAN[0], NOISE[0]), (NOISE[0], CLEAR))):
        w = len(text) * fs * .6 + 24
        cx = lay.w - 20 - w if lay.narrow else lay.x
        words.append(f'<g class="{mo.visible(*span)}"{OFF}><rect x="{f(cx)}" y="{f(lay.chip_y - fs * 1.35)}" width="{f(w)}" height="{f(fs * 1.95)}" rx="{f(fs * .98)}" fill="{c["paper"]}" fill-opacity=".86" stroke="{c["frame"]}"/>'
                     f'<text x="{f(cx + 12)}" y="{f(lay.chip_y)}" class="m" font-size="{fs}" fill="{c["soft"]}">{esc(text)}</text></g>')

    stop = lambda o, colour, a: f'<stop offset="{o}" stop-color="{colour}" stop-opacity="{a}"/>'
    if lay.narrow:
        fade = f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">{stop(0, c["paper"], 1)}{stop(1, c["paper"], 0)}</linearGradient>'
        shade = f'<rect y="{f(lay.oy - 2)}" width="{lay.w}" height="34" fill="url(#fade)"/>'
    else:
        fade = f'<linearGradient id="fade" x1="0" x2="1">{stop(0, c["paper"], 1)}{stop(.3, c["paper"], .86)}{stop(.62, c["paper"], .34)}{stop(1, c["paper"], 0)}</linearGradient>'
        shade = f'<rect x="{lay.ox - 1}" width="360" height="{lay.h}" fill="url(#fade)"/>'
    defs = (f'<clipPath id="card"><rect width="{lay.w}" height="{lay.h}" rx="{lay.r}"/></clipPath><clipPath id="band"><rect y="{f(top)}" width="{band}" height="{f(tall)}"/></clipPath>{fade}'
            f'<radialGradient id="bloom" cx="0" cy="0" r="1">{stop(0, c["bloom"], c["bloom_o"])}{stop(1, c["bloom"], 0)}</radialGradient>'
            f'<radialGradient id="lamp">{stop(0, c["glow"], .55)}{stop(1, c["glow"], 0)}</radialGradient><radialGradient id="lamp2">{stop(0, "#ff5fa2", c["heat"])}{stop(1, "#ff5fa2", 0)}</radialGradient>'
            f'<linearGradient id="petal" x1="0" y1="0" x2=".3" y2="1">{stop(0, c["petal"][0], 1)}{stop(1, c["petal"][1], 1)}</linearGradient>'
            f'<linearGradient id="ray" x1="0" x2="1">{stop(0, c["line"], 0)}{stop(1, c["line"], .34)}</linearGradient>'
            f'<linearGradient id="tail" gradientUnits="userSpaceOnUse" x1="{0 if night else -14}" x2="{96 if night else -90}" y1="0" y2="1">{stop(0, "#fff", .95)}{stop(1, "#fff", 0)}</linearGradient>'
            f'<linearGradient id="dots" x1="0" x2="1">{stop(0, "#fff", 1)}{stop(1 if lay.narrow else .5, "#fff", 0)}</linearGradient><mask id="dotm"><rect width="{lay.w}" height="{lay.h}" fill="url(#dots)"/></mask>'
            f'<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.6" fill="{c["grid"]}" fill-opacity="{c["grid_o"]}"/></pattern>')
    drop = lay.h * 1.05
    fonts = "".join(f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{b64(ASSETS / 'fonts' / file)})}}" for name, file in (("NunitoY", "nunito-800.woff2"), ("JetY", "jetbrains-mono-700.woff2")))
    style = fonts + f"""
.n{{font-family:NunitoY,Nunito,{CJK[lang]}'Segoe UI',sans-serif;font-weight:800;white-space:pre}}
.m{{font-family:JetY,{CJK[lang]}ui-monospace,Consolas,monospace;font-weight:700}}
.cur{{animation:blink 1.1s step-end infinite}}@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
.beacon{{animation:pulse 1.9s ease-in-out infinite}}@keyframes pulse{{50%{{opacity:.12}}}}
.lamp{{animation:lamp 5s ease-in-out infinite}}@keyframes lamp{{0%,100%{{opacity:.35}}40%{{opacity:.75}}55%{{opacity:.6}}70%{{opacity:.8}}}}
.tw{{animation:tw 4s ease-in-out infinite}}@keyframes tw{{0%,100%{{opacity:.9}}50%{{opacity:.08}}}}
.shoot{{animation:shoot 9s linear infinite}}.s1{{animation-duration:13s;animation-delay:-6s}}@keyframes shoot{{0%,70%{{opacity:0;transform:translateX(60px)}}73%{{opacity:1}}80%,100%{{opacity:0;transform:translateX(-230px)}}}}
.plane{{animation:plane 26s linear infinite}}@keyframes plane{{0%{{opacity:0;transform:translateX(0)}}6%,88%{{opacity:1}}100%{{opacity:0;transform:translateX(470px)}}}}
.hairL{{animation:hairL 4.4s ease-in-out infinite}}@keyframes hairL{{0%,100%{{transform:rotate(-.5deg)}}50%{{transform:rotate(1.1deg)}}}}
.hairR{{animation:hairR 5.1s ease-in-out infinite}}@keyframes hairR{{0%,100%{{transform:rotate(.6deg)}}50%{{transform:rotate(-1deg)}}}}
.cat{{animation:cat 3.6s ease-in-out infinite}}@keyframes cat{{50%{{transform:scale(1.004,1.028)}}}}
.steam{{animation:steam 5.1s ease-in-out infinite}}@keyframes steam{{0%{{opacity:0;transform:translateY(12px) scaleY(.7)}}35%{{opacity:1}}100%{{opacity:0;transform:translateY(-26px) scaleY(1.15)}}}}
.fall{{animation:fall 15s linear infinite}}@keyframes fall{{0%{{opacity:0;transform:translate(0,0) rotate(0)}}7%{{opacity:.95}}35%{{transform:translate({f(-lay.w * .16)}px,{f(drop * .36)}px) rotate(170deg)}}60%{{transform:translate({f(-lay.w * .22)}px,{f(drop * .62)}px) rotate(300deg)}}92%{{opacity:.95}}100%{{opacity:0;transform:translate({f(-lay.w * .4)}px,{f(drop)}px) rotate(560deg)}}}}
.flip{{animation:flip 3.1s ease-in-out infinite}}@keyframes flip{{0%,100%{{transform:scale(1,.9)}}50%{{transform:scale(.8,.22)}}}}
{mo.css()}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    label = "Niansia. " + (" × ".join(subjects)) + ". " + "; ".join(f"{r['before']} {floor2(r['before_score'])} → {r['after']} {floor2(r['after_score'])}" for r in art.labels)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{lay.w}" height="{lay.h}" viewBox="0 0 {lay.w} {lay.h}" role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>'
            f'<defs>{defs}</defs><style>{style}</style><g clip-path="url(#card)"><rect width="{lay.w}" height="{lay.h}" fill="{c["paper"]}"/>'
            f'<g {place}>{"".join(scene)}</g>{shade}<rect width="{f(lay.w * .5)}" height="{f(lay.h * .72)}" fill="url(#bloom)"/><rect width="{lay.w}" height="{f(lay.oy) if lay.narrow else lay.h}" fill="url(#grid)" mask="url(#dotm)"/>'
            f'{"".join(petals)}{noise}{ray}{"".join(boxes)}{bubble}{"".join(words)}</g>'
            # inset, because Chrome never clears the half-covered pixels just outside an animated SVG and they add up to a grey line
            f'<rect x="1.5" y="1.5" width="{lay.w - 3}" height="{lay.h - 3}" rx="{lay.r - 1.5}" fill="none" stroke="{c["frame"]}"/></svg>')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ASSETS / "hero")
    ap.add_argument("--lang", choices=WORDS, help="only this language")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    title = json.loads((PROFILE / "niansia-title.json").read_text(encoding="utf-8"))
    for theme, scene in SCENES.items():
        art = Art(scene)
        for lang in ([a.lang] if a.lang else WORDS):
            for lay, size in ((WIDE, ""), (NARROW, "-narrow")):
                p = a.out / f"hero-{lang}{size}-{theme}.svg"
                p.write_text(hero(art, theme, lang, lay, (title["path"], title["advance"])), encoding="utf-8", newline="\n")
                print(p.name, f"{p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
