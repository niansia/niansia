"""Cut the small pictures of the project menu: python tools/project_pictures.py ../niansia.github.io

They are crops of real output that the website already shows, all 480 x 270 with round corners.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SITE, OUT, W, H, UP = Path(sys.argv[1]) / "assets", Path("assets/readme/projects"), 480, 270, 4


def cut(path: str, x: int, y: int, w: int) -> Image.Image:
    return Image.open(SITE / path).convert("RGB").resize((W, H), Image.LANCZOS, (x, y, x + w, y + w * H / W))


def fit(path: str, box: tuple[int, int, int, int]) -> Image.Image:
    """A detail in the middle of its own background colour."""
    im = Image.open(SITE / path).convert("RGB").crop(box)
    out = Image.new("RGB", (W, H), im.getpixel((2, 2)))
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    out.paste(im, (0, (H - im.height) // 2))
    return out


def lumigrid() -> Image.Image:
    """The photo as taken on the left, LumiGrid's result on the right."""
    dark, light = (cut(f"work/cards/home-lumigrid-{k}.webp", 0, 0, 853) for k in ("in", "out"))
    light.paste(dark.crop((0, 0, W // 2, H)), (0, 0))
    ImageDraw.Draw(light).rectangle((W // 2 - 1, 0, W // 2 + 1, H), fill="white")
    return light


PICTURES = {
    "zerostel": cut("work/cards/hero-zerostel.webp", 22, 470, 640),
    "lumigrid": lumigrid(),
    "taiwan-exam": cut("work/cards/home-taiwan-exam.webp", 20, 62, 610),
    "adversarial-lab": fit("og/adversarial-demo.jpg", (522, 72, 1150, 324)),
    "chromarecover": cut("og/chromarecover-demo.jpg", 345, 168, 440),
    "kcrashlab": fit("work/cards/hero-kcrashlab.webp", (738, 212, 1200, 412)),
}

OUT.mkdir(parents=True, exist_ok=True)
big = Image.new("L", (W * UP, H * UP))
ImageDraw.Draw(big).rounded_rectangle((0, 0, W * UP - 1, H * UP - 1), 18 * UP, fill=255)
mask = big.resize((W, H), Image.LANCZOS)
ring = Image.new("L", (W * UP, H * UP))
ImageDraw.Draw(ring).rounded_rectangle((0, 0, W * UP - 1, H * UP - 1), 18 * UP, outline=90, width=2 * UP)
for name, im in PICTURES.items():
    im.paste((128, 128, 140), mask=ring.resize((W, H), Image.LANCZOS))   # a thin edge, so pale ones show on a white page
    im.putalpha(mask)
    im.save(OUT / f"{name}.webp", quality=88, method=6)
