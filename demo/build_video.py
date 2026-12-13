"""Render the Backlog demo film from real captures.

The film is built frame by frame at 1920x1080 and piped straight into ffmpeg.
Narration is local Piper TTS; the music bed is synthesised with ffmpeg.

    python demo/build_video.py --stills
    python demo/build_video.py
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "demo" / "assets"
NARRATION = ROOT / "demo" / "narration"
PREVIEW = ROOT / "demo" / "preview" / "video"
OUT = ROOT / "demo" / "Backlog-Demo.mp4"

W, H = 1920, 1080
FPS = 24

# Palette, sampled from the product.
BG = (13, 31, 27)
BG_DEEP = (9, 23, 20)
CARD = (21, 44, 38)
CARD2 = (25, 48, 42)
BORDER = (42, 72, 64)
MINT = (126, 224, 184)
TEXT = (243, 243, 238)
MUTED = (169, 191, 183)
DIM = (109, 134, 126)
RED = (229, 143, 142)
RED_DEEP = (151, 66, 66)
GOLD = (227, 190, 137)

FONT_DIR = Path(os.environ.get("INTER_DIR", Path.home() / "AppData/Local/Temp/opencode/fonts/inter/extras/ttf"))
FONT_CANDIDATES = {
    "regular": [FONT_DIR / "Inter-Regular.ttf", Path(r"C:\Windows\Fonts\segoeui.ttf")],
    "medium": [FONT_DIR / "Inter-Medium.ttf", Path(r"C:\Windows\Fonts\segoeui.ttf")],
    "semibold": [FONT_DIR / "Inter-SemiBold.ttf", Path(r"C:\Windows\Fonts\seguisb.ttf")],
    "bold": [FONT_DIR / "Inter-Bold.ttf", Path(r"C:\Windows\Fonts\segoeuib.ttf")],
    "italic": [FONT_DIR / "Inter-Italic.ttf", Path(r"C:\Windows\Fonts\segoeuii.ttf")],
    "serif": [Path(r"C:\Windows\Fonts\georgiai.ttf"), Path(r"C:\Windows\Fonts\georgia.ttf")],
    "serif_bold": [Path(r"C:\Windows\Fonts\georgiab.ttf"), Path(r"C:\Windows\Fonts\georgia.ttf")],
    "mono": [Path(r"C:\Windows\Fonts\consola.ttf"), Path(r"C:\Windows\Fonts\cour.ttf")],
}
_fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in _fonts:
        for path in FONT_CANDIDATES[kind]:
            if path.exists():
                _fonts[key] = ImageFont.truetype(str(path), size)
                break
        else:
            _fonts[key] = ImageFont.load_default()
    return _fonts[key]


def mix(a, b, t: float):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def appear(t: float, start: float, dur: float = 0.55) -> float:
    return ease_out((t - start) / dur)


# ---------------------------------------------------------------------------
# layout helpers
# ---------------------------------------------------------------------------

def draw_text(d: ImageDraw.ImageDraw, xy, s, f, fill, anchor="lt", tracking=0):
    x, y = xy
    if not tracking:
        d.text((x, y), s, font=f, fill=fill, anchor=anchor)
        return
    total = sum(f.getlength(c) for c in s) + tracking * max(0, len(s) - 1)
    if anchor[0] == "r":
        x -= total
    elif anchor[0] == "m":
        x -= total / 2
    if anchor[1] == "m":
        y -= f.size / 2
    elif anchor[1] == "s":
        y -= f.size
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor="lt")
        x += f.getlength(ch) + tracking


def wrap(d: ImageDraw.ImageDraw, s: str, f, max_width: int) -> list[str]:
    words = s.split()
    lines: list[str] = []
    line = ""
    for word in words:
        trial = f"{line} {word}".strip()
        if d.textlength(trial, font=f) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def para(d: ImageDraw.ImageDraw, x, y, s, f, fill, max_width, spacing=1.22, alpha=1.0,
         bg=BG):
    colour = mix(bg, fill, alpha) if alpha < 1 else fill
    lines = wrap(d, s, f, max_width)
    for line in lines:
        d.text((x, y), line, font=f, fill=colour, anchor="lt")
        y += int(f.size * spacing)
    return y


def heading(d: ImageDraw.ImageDraw, x, y, lines: list[str], size: int, fill=TEXT,
            spacing=1.05, alpha=1.0, bg=BG):
    f = font("semibold", size)
    colour = mix(bg, fill, alpha) if alpha < 1 else fill
    for line in lines:
        d.text((x, y), line, font=f, fill=colour, anchor="lt")
        y += int(size * spacing)
    return y


def pill(d: ImageDraw.ImageDraw, x, y, w, h, label, f, fill=CARD, outline=BORDER,
         colour=TEXT, tracking=0, radius=None):
    radius = h // 2 if radius is None else radius
    d.rounded_rectangle((x, y, x + w, y + h), radius=radius, fill=fill,
                        outline=outline, width=2)
    tw = sum(f.getlength(c) + tracking for c in label) if tracking else d.textlength(label, font=f)
    draw_text(d, (x + (w - tw) / 2, y + (h - f.size) / 2 - 2), label, f, colour,
              tracking=tracking)


def chip(d: ImageDraw.ImageDraw, x, y, label, f, fill=CARD, outline=BORDER,
         colour=TEXT, padx=22, h=46):
    w = int(d.textlength(label, font=f) + padx * 2)
    d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=fill,
                        outline=outline, width=2)
    d.text((x + padx, y + (h - f.size) / 2 - 2), label, font=f, fill=colour)
    return w


def rounded_image(im: Image.Image, radius=18) -> Image.Image:
    im = im.convert("RGBA")
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1),
                                           radius=radius, fill=255)
    im.putalpha(mask)
    return im


def paste(base: Image.Image, im: Image.Image, x, y, shadow=True):
    if shadow:
        key = (im.width, im.height)
        if key not in _shadow_cache:
            sh = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle(
                (40, 45, 40 + im.width, 45 + im.height), radius=24,
                fill=(0, 0, 0, 150))
            _shadow_cache[key] = sh.filter(ImageFilter.GaussianBlur(26))
        base.alpha_composite(_shadow_cache[key], (x - 40, y - 40))
    base.alpha_composite(im, (x, y))


_shadow_cache: dict[tuple[int, int], Image.Image] = {}


def browser_frame(src: Path | Image.Image, url: str, width: int, bar=42,
                  crop=None) -> Image.Image:
    im = src if isinstance(src, Image.Image) else Image.open(src)
    im = im.convert("RGB")
    if crop:
        im = im.crop(crop)
    body_h = int(width * im.height / im.width)
    body_h = min(body_h, 900)
    shot = im.resize((width, body_h), Image.Resampling.LANCZOS)
    card = Image.new("RGBA", (width, bar + body_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, width - 1, bar + body_h - 1), radius=18,
                        fill=CARD, outline=BORDER, width=2)
    card.alpha_composite(shot.convert("RGBA"), (0, bar))
    # url bar
    d.rectangle((2, 2, width - 3, bar), fill=CARD)
    for i, cx in enumerate((24, 46, 68)):
        d.ellipse((cx - 5, bar // 2 - 5, cx + 5, bar // 2 + 5), fill=BORDER)
    f = font("mono", 14)
    tw = d.textlength(url, font=f)
    d.text(((width - tw) / 2, bar // 2 - 9), url, font=f, fill=MUTED)
    # The screenshot has square corners; the outer mask rounds the card.
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, bar + body_h - 1),
                                           radius=18, fill=255)
    card.putalpha(mask)
    d.rounded_rectangle((1, 1, width - 2, bar + body_h - 2), radius=17,
                        outline=BORDER, width=2)
    return card


def cover(im: Image.Image, zoom=1.0, fx=0.5, fy=0.5) -> Image.Image:
    im = im.convert("RGB")
    target = W / H
    if im.width / im.height > target:
        cw, ch = im.height * target, im.height
    else:
        cw, ch = im.width, im.width / target
    cw, ch = cw / zoom, ch / zoom
    left = (im.width - cw) * fx
    top = (im.height - ch) * fy
    return im.crop((int(left), int(top), int(left + cw), int(top + ch))).resize(
        (W, H), Image.Resampling.LANCZOS)


def rounded_crop(src: Path | Image.Image, box, w, h, radius=14) -> Image.Image:
    im = src if isinstance(src, Image.Image) else Image.open(src)
    im = im.convert("RGB").crop(box).resize((w, h), Image.Resampling.LANCZOS)
    return rounded_image(im, radius)


# ---------------------------------------------------------------------------
# background and chrome
# ---------------------------------------------------------------------------

def build_background() -> Image.Image:
    im = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(80, W, 96):
        d.line((x, 0, x, H), fill=(255, 255, 255, 5), width=1)
    for y in range(80, H, 96):
        d.line((0, y, W, y), fill=(255, 255, 255, 4), width=1)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((1180, -420, 2200, 560), fill=(126, 224, 184, 22))
    g.ellipse((-480, 560, 720, 1500), fill=(126, 224, 184, 12))
    g.ellipse((700, 700, 1700, 1500), fill=(80, 150, 130, 10))
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    return Image.alpha_composite(im, glow)


BG_IMAGE = build_background()


def _gradient(alpha_top=170, top_end=300, alpha_bottom=210, bottom_start=760) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for y in range(0, top_end):
        a = int(alpha_top * (1 - y / top_end) ** 1.4)
        d.line((0, y, W, y), fill=(6, 16, 14, a))
    for y in range(bottom_start, H):
        p = (y - bottom_start) / (H - bottom_start)
        a = int(alpha_bottom * p ** 1.3)
        d.line((0, y, W, y), fill=(6, 16, 14, a))
    return layer


CHROME_GRAD = _gradient()
BOTTOM_GRAD = _gradient(alpha_top=0, top_end=1)


def logo(d: ImageDraw.ImageDraw, x, y, scale=1.0, colour=TEXT):
    s = int(34 * scale)
    d.rounded_rectangle((x, y, x + s, y + s), radius=8, outline=MINT, width=2)
    for i in range(3):
        yy = y + 10 + i * 7
        d.line((x + 9, yy, x + s - 9, yy), fill=MINT, width=2)
    f = font("semibold", int(27 * scale))
    d.text((x + s + 14, y + 2 * scale), "Backlog", font=f, fill=colour)


def chrome(im: Image.Image, progress: float, caption: str | None = None,
           section: str | None = None, brand=True, top=True):
    im.alpha_composite(CHROME_GRAD if top else BOTTOM_GRAD)
    d = ImageDraw.Draw(im)
    if brand:
        logo(d, 110, 70)
        f = font("mono", 13)
        draw_text(d, (W - 110, 82), "RACK IT UP 2026", f, MUTED, anchor="rt", tracking=2)
        if section:
            draw_text(d, (W - 110, 108), section.upper(), font("mono", 11), DIM,
                      anchor="rt", tracking=2)
    if caption:
        cf = font("medium", 23)
        d.rounded_rectangle((110, 992, 114, 1028), radius=2, fill=MINT)
        lines = wrap(d, caption, cf, 1560)
        yy = 990
        for line in lines[:2]:
            d.text((132, yy), line, font=cf, fill=TEXT)
            yy += 31
    # progress
    d.rectangle((0, H - 4, W, H), fill=(26, 48, 42))
    d.rectangle((0, H - 4, int(W * max(0.0, min(1.0, progress))), H), fill=MINT)


def fade_to_bg(im: Image.Image, t: float, dur: float, fade=0.38) -> Image.Image:
    a = min(1.0, t / fade, (dur - t) / fade)
    if a >= 1:
        return im
    return Image.blend(BG_IMAGE, im, max(0.0, a))


# ---------------------------------------------------------------------------
# timeline
# ---------------------------------------------------------------------------

SCENES = [
    {"name": "cold", "dur": 6.0, "vo": [("vo1", 0.5)], "caption": None},
    {"name": "problem", "dur": 13.5, "vo": [("vo2", 0.5)],
     "caption": "A plan goes stale the moment a notice lands."},
    {"name": "landing", "dur": 12.5, "vo": [("vo3", 0.5)],
     "caption": "Upload a syllabus. Confirm. Get a plan around real availability."},
    {"name": "adaption", "dur": 8.0, "vo": [("vo9", 0.5)],
     "caption": "Adaption AI reads the syllabus — subjects, units, dates — and builds the plan."},
    {"name": "today", "dur": 11.0, "vo": [("vo4", 0.5)],
     "caption": "Today: one next action, the work left, three real deadlines."},
    {"name": "change", "dur": 19.0, "vo": [("vo5a", 0.6), ("vo5b", 9.8)],
     "caption": "Paste a notice. See the old date, the new date, and the source quote."},
    {"name": "after", "dur": 10.0, "vo": [("vo6", 0.5)],
     "caption": "Approve once. The plan is rebuilt around 29 December."},
    {"name": "worlds", "dur": 15.5, "vo": [("vo7", 0.5)],
     "caption": "Three Worlds, light and dark. Next.js, FastAPI, Postgres + RLS."},
    {"name": "close", "dur": 9.0, "vo": [("vo8", 0.7)], "caption": None},
]
_clock = 0.0
for _scene in SCENES:
    _scene["start"] = _clock
    _clock += _scene["dur"]
TOTAL = _clock

VO_AT: list[tuple[str, float]] = []
for _scene in SCENES:
    for _name, _lead in _scene["vo"]:
        VO_AT.append((_name, _scene["start"] + _lead))


# ---------------------------------------------------------------------------
# assets
# ---------------------------------------------------------------------------

def load(name: str) -> Image.Image:
    return Image.open(ASSETS / name).convert("RGB")


TODAY_CROP = (500, 0, 2860, 1475)         # 16:10, main column
CR_PAGE_CROP = (480, 120, 2400, 1320)     # 16:10, form
SETTINGS_CROP = (1030, 150, 2680, 1010)   # world + mode card
WORLD_FILES = [
    ("settings-campus-light.png", "CAMPUS", "Light", (247, 242, 235), (90, 91, 214)),
    ("settings-common-room-dark.png", "COMMON ROOM", "Dark", (245, 236, 210), (166, 84, 73)),
    ("settings-grand-line-light.png", "GRAND LINE", "Light", (248, 240, 215), (176, 40, 40)),
]
_landing = cover(load("landing-campus-light.png"))
_cr_page = load("change-radar-filled.png")
_diff = load("change-radar-card.png")
_before = load("today-before.png")
_after = load("today-after.png")
_tech_start = 8.4

_today_frame = browser_frame(_before, "backlog-tawny.vercel.app/today", 1130,
                             crop=TODAY_CROP)
_cr_frame = browser_frame(_cr_page, "backlog-tawny.vercel.app/change-radar", 1150,
                          crop=CR_PAGE_CROP)
_diff_card = rounded_image(
    _diff.resize((1500, int(1500 * _diff.height / _diff.width)), Image.Resampling.LANCZOS),
    22,
)
_world_frames = [
    browser_frame(load(n), "backlog-tawny.vercel.app/settings", 1140,
                  crop=SETTINGS_CROP)
    for n, _, _, _, _ in WORLD_FILES
]
_after_box = (990, 910, 2370, 1048)
_before_strip = rounded_crop(_before, _after_box, 1460, 138, 14)
_after_strip = rounded_crop(_after, _after_box, 1460, 138, 14)


# ---------------------------------------------------------------------------
# scenes
# ---------------------------------------------------------------------------

def scene_cold(t: float, dur: float) -> Image.Image:
    im = BG_IMAGE.copy()
    d = ImageDraw.Draw(im)
    a0 = appear(t, 0.2)
    a1 = appear(t, 0.55)
    a2 = appear(t, 0.95)
    a3 = appear(t, 1.55)
    a4 = appear(t, 2.3)

    draw_text(d, (130, 232), "A PRODUCT FILM  /  RACK IT UP 2026", font("mono", 15),
              mix(BG, MINT, a0), tracking=3)
    y = 310 + int((1 - a1) * 26)
    d.text((130, y), "Your college", font=font("semibold", 94), fill=mix(BG, TEXT, a1))
    y = 410 + int((1 - a1) * 26)
    d.text((130, y), "changes the plan.", font=font("semibold", 94), fill=mix(BG, TEXT, a1))
    y = 545 + int((1 - a2) * 24)
    d.text((130, y), "Backlog replans it.", font=font("serif", 96),
           fill=mix(BG, MINT, a2))
    d.text((134, 690), "An academic copilot for college students.",
           font=font("regular", 29), fill=mix(BG, MUTED, a3))

    # A quiet date change on the right, foreshadowing the demo.
    if a4 > 0:
        x = 1374
        d.line((x, 320, x, 720), fill=mix(BG, BORDER, a4), width=2)
        draw_text(d, (x + 40, 324), "THE PLAN MOVES", font("mono", 13),
                  mix(BG, DIM, a4), tracking=3)
        f_old = font("semibold", 46)
        d.text((x + 40, 380), "22 DEC", font=f_old, fill=mix(BG, MUTED, a4))
        d.line((x + 40, 412, x + 246, 412), fill=mix(BG, RED, a4), width=3)
        d.text((x + 40, 436), "↓", font=font("regular", 34), fill=mix(BG, DIM, a4))
        d.text((x + 40, 500), "29 DEC", font=font("semibold", 70),
               fill=mix(BG, MINT, a4))
        d.text((x + 44, 600), "A plan that re-checks itself.", font=font("regular", 20),
               fill=mix(BG, MUTED, a4))
    return fade_to_bg(im, t, dur, 0.55)


def scene_problem(t: float, dur: float) -> Image.Image:
    im = BG_IMAGE.copy()
    d = ImageDraw.Draw(im)
    chrome(im, (SCENES[1]["start"] + t) / TOTAL, None, "01 / the problem")
    d = ImageDraw.Draw(im)

    a = appear(t, 0.1)
    draw_text(d, (130, 170), "01 / THE PROBLEM", font("mono", 15), mix(BG, MINT, a),
              tracking=3)
    heading(d, 130, 220, ["A plan is only useful", "until the college changes something."],
            58, alpha=a)

    # timeline
    ty = 690
    prog = ease_out(t / 9.5)
    d.line((150, ty, 1770, ty), fill=BORDER, width=2)
    d.line((150, ty, 150 + int(1620 * prog), ty), fill=mix(BG, MINT, 0.75), width=2)

    nodes = [
        (330, "WEEK 1", "Plan made from the syllabus", 0.7, MINT),
        (960, "WEEK 4", "Notice moves the mid-sem", 4.1, MINT),
        (1590, "WEEK 5", "The plan is fiction", 8.2, RED),
    ]
    for x, week, label, start, colour in nodes:
        aa = appear(t, start)
        if aa <= 0:
            continue
        r = 11
        d.ellipse((x - r, ty - r, x + r, ty + r), fill=mix(BG, colour, aa))
        draw_text(d, (x + 28, ty - 78), week, font("mono", 14), mix(BG, MINT, aa),
                  tracking=2)
        d.text((x + 28, ty + 30), label, font=font("medium", 24), fill=mix(BG, TEXT, aa))

    # old date to new date, above the middle node
    if t > 3.4:
        a_old = appear(t, 3.4, 0.5) * (1 - appear(t, 5.0, 0.4))
        a_new = appear(t, 5.0, 0.5)
        if a_old > 0:
            pill(d, 842, 535, 236, 58, "22 DEC", font("mono", 22),
                 fill=CARD, outline=BORDER, colour=mix(BG, RED, a_old))
            d.line((850, 564, 1070, 564), fill=mix(BG, RED, a_old), width=3)
        if a_new > 0:
            pill(d, 842, 535, 236, 58, "29 DEC", font("mono", 22),
                 fill=CARD2, outline=MINT, colour=mix(BG, MINT, a_new))
            draw_text(d, (1112, 552), "THE MOVE", font("mono", 12), mix(BG, MUTED, a_new),
                      tracking=2)
            d.line((960, 593, 960, 678), fill=mix(BG, MINT, a_new * 0.45), width=2)

    aq = appear(t, 10.2)
    if aq > 0:
        d.rectangle((130, 892, 136, 936), fill=mix(BG, MINT, aq))
        d.text((160, 896), "One missed notice becomes a backlog.",
               font=font("semibold", 31), fill=mix(BG, TEXT, aq))
    return fade_to_bg(im, t, dur)


def scene_landing(t: float, dur: float) -> Image.Image:
    p = t / dur
    base = cover(_landing, zoom=1.025 + 0.045 * p, fx=0.5, fy=0.5).convert("RGBA")
    im = base
    d = ImageDraw.Draw(im)
    # A label over the nav, with a dark chip so it reads on the light page.
    a = appear(t, 0.4)
    d.rounded_rectangle((110, 150, 326, 196), radius=23, fill=(13, 31, 27))
    draw_text(d, (132, 162), "02 / THE PRODUCT", font("mono", 13),
              mix(BG, MINT, a), tracking=2)
    chrome(im, (SCENES[2]["start"] + t) / TOTAL,
           "Upload a syllabus. Confirm. Get a plan around real availability.",
           "02 / the product", brand=False, top=False)
    return fade_to_bg(im, t, dur)


def scene_adaption(t: float, dur: float) -> Image.Image:
    """Adaption AI reads the syllabus and builds the plan."""
    im = BG_IMAGE.copy()
    d = ImageDraw.Draw(im)
    chrome(im, (SCENES[3]["start"] + t) / TOTAL,
           "Adaption AI reads the syllabus — subjects, units, dates — and builds the plan.",
           "03 / adaption ai", brand=False, top=False)
    d = ImageDraw.Draw(im)

    a = appear(t, 0.1)
    draw_text(d, (120, 168), "03 / ADAPTION AI", font("mono", 15), mix(BG, MINT, a),
              tracking=3)

    # Left side: syllabus document going in
    if t > 0.5:
        ad = appear(t, 0.5)
        draw_text(d, (120, 230), "IN", font("semibold", 72), mix(BG, TEXT, ad))
        para(d, 122, 320, "Uploaded syllabus PDF → sent to Adaption AI",
             font("regular", 24), MUTED, 520, spacing=1.3, alpha=ad)
        d.rounded_rectangle((120, 430, 560, 620), radius=18, fill=CARD,
                            outline=mix(BG, BORDER, ad), width=2)
        d.text((148, 452), "syllabus_cs201.pdf", font=font("mono", 16),
               fill=mix(BG, TEXT, ad))
        draw_text(d, (148, 490), "CS201 · Data Structures", font("semibold", 20), mix(BG, MINT, ad))
        draw_text(d, (148, 522), "Mid-sem → 22 Dec", font("regular", 18), mix(BG, TEXT, ad))
        draw_text(d, (148, 550), "End sem → 15 Jan", font("regular", 18), mix(BG, TEXT, ad))

    # Arrow
    if t > 2.5:
        ad = appear(t, 2.5)
        d.text((600, 515), "→", font=font("semibold", 80),
               fill=mix(BG, MINT, ad))

    # Right side: plan coming out
    if t > 3.5:
        ad = appear(t, 3.5)
        draw_text(d, (680, 230), "OUT", font("semibold", 72), mix(BG, TEXT, ad))
        para(d, 682, 320, "Adaption AI returns units, topics, and events — "
             "ready to confirm and replan.", font("regular", 24), MUTED, 520,
             spacing=1.3, alpha=ad)
        d.rounded_rectangle((680, 430, 1120, 620), radius=18, fill=CARD2,
                            outline=mix(BG, MINT, ad), width=2)
        d.text((708, 452), "Plan: CS201 Data Structures", font=font("mono", 16),
               fill=mix(BG, TEXT, ad))
        draw_text(d, (708, 490), "14 units · 42 topics", font("semibold", 20), mix(BG, MINT, ad))
        draw_text(d, (708, 522), "3 events detected", font("regular", 18), mix(BG, TEXT, ad))
        draw_text(d, (708, 550), "Auto-confirmed on approve", font("regular", 18), mix(BG, TEXT, ad))

    return fade_to_bg(im, t, dur)


def scene_today(t: float, dur: float) -> Image.Image:
    im = BG_IMAGE.copy()
    d = ImageDraw.Draw(im)
    chrome(im, (SCENES[4]["start"] + t) / TOTAL,
           "Today: one next action, the work left, three real deadlines.", "04 / today")
    d = ImageDraw.Draw(im)

    a = appear(t, 0.1)
    draw_text(d, (120, 168), "04 / TODAY", font("mono", 15), mix(BG, MINT, a), tracking=3)
    d.text((120, 220), "One next action.", font=font("semibold", 64),
           fill=mix(BG, TEXT, a))
    para(d, 122, 330, "No dashboard to interpret. The next study block, the work left, "
         "and three real deadlines.", font("regular", 27), MUTED, 520, spacing=1.35,
         alpha=appear(t, 0.6))

    chips = [("21  SESSIONS", 0.9), ("3  DEADLINES", 1.15), ("1  NEXT ACTION", 1.4)]
    y = 560
    for label, start in chips:
        aa = appear(t, start)
        if aa > 0:
            chip(d, 120, y, label, font("mono", 14), fill=CARD,
                 outline=mix(BG, BORDER, aa), colour=mix(BG, TEXT, aa), h=50)
            y += 70

    frame = _today_frame
    paste(im, frame, 700, 205)
    d = ImageDraw.Draw(im)

    # Outline the next-up card inside the screenshot.
    if t > 2.0:
        pulse = 0.65 + 0.35 * math.sin((t - 2.0) * 2.8)
        a2 = appear(t, 2.0)
        x0, y0, x1, y1 = 942, 348, 1585, 531
        d.rounded_rectangle((x0, y0, x1, y1), radius=20, outline=mix(BG, MINT, a2), width=4)
        d.rounded_rectangle((x0 - 8, y0 - 8, x1 + 8, y1 + 8), radius=24,
                            outline=mix(BG, MINT, a2 * (0.15 + 0.2 * pulse)), width=2)
    return fade_to_bg(im, t, dur)


def _draw_cursor(d: ImageDraw.ImageDraw, x, y, scale=1.0, alpha=1.0):
    pts = [(0, 0), (0, 34), (9, 26), (16, 42), (24, 38), (17, 23), (29, 23)]
    pts = [(x + px * scale, y + py * scale) for px, py in pts]
    d.polygon(pts, fill=mix(BG, (250, 250, 245), alpha), outline=mix(BG, BG_DEEP, alpha))
    d.line(pts + [pts[0]], fill=mix(BG, BG_DEEP, alpha), width=2)


def scene_change(t: float, dur: float) -> Image.Image:
    im = BG_IMAGE.copy()
    caption = "Paste a notice. See the old date, the new date, and the source quote."
    if t > 13.5:
        caption = "Nothing is applied until you approve."
    if t > 16.8:
        caption = "Approved. The plan is rebuilt around the new date."
    chrome(im, (SCENES[4]["start"] + t) / TOTAL, caption, "04 / change radar")
    d = ImageDraw.Draw(im)

    a = appear(t, 0.1)
    draw_text(d, (120, 168), "04 / CHANGE RADAR", font("mono", 15), mix(BG, MINT, a),
              tracking=3)

    if t < 6.6:
        d.text((120, 220), "A notice lands.", font=font("semibold", 60),
               fill=mix(BG, TEXT, a))
        para(d, 122, 304, "Paste the real text. Backlog matches it to the event already "
             "in the plan.", font("regular", 24), MUTED, 520, spacing=1.3,
             alpha=appear(t, 0.5))
        paste(im, _cr_frame, 700, 180)
        d = ImageDraw.Draw(im)
        aa = appear(t, 2.4)
        if aa > 0:
            d.rounded_rectangle((800, 626, 978, 689), radius=31,
                                outline=mix(BG, MINT, aa), width=3)
    else:
        # The diff card takes over.
        fade = appear(t, 6.6, 0.45)
        d.text((120, 220), "It finds the change.", font=font("semibold", 58),
               fill=mix(BG, TEXT, fade))
        para(d, 122, 304, "The event, the old date, the new date, and the exact quote.",
             font("regular", 24), MUTED, 900, spacing=1.3, alpha=fade)

        paste(im, _diff_card, 210, 405)
        d = ImageDraw.Draw(im)

        # The approve action sits inside the captured card.
        if t > 14.0 and t < 16.9:
            ac = appear(t, 14.0, 0.6) * (1 - appear(t, 16.7, 0.2))
            start = (1740, 960)
            end = (1568, 868)
            p = ease((t - 14.0) / 1.8)
            cx = start[0] + (end[0] - start[0]) * p
            cy = start[1] + (end[1] - start[1]) * p
            _draw_cursor(d, cx, cy, 1.0, ac)
        if t > 15.8:
            ar = appear(t, 15.8, 0.3)
            pulse = 0.7 + 0.3 * math.sin((t - 15.8) * 4.0)
            d.rounded_rectangle((1394, 823, 1676, 911), radius=46,
                                outline=mix(BG, MINT, ar * (0.35 + 0.25 * pulse)), width=3)
        if t > 16.8:
            ac = appear(t, 16.8, 0.3)
            d.rounded_rectangle((1394, 825, 1676, 909), radius=40,
                                fill=mix(BG, MINT, ac))
            label = "APPROVED"
            lf = font("semibold", 23)
            tw = d.textlength(label, font=lf) + 40
            x0 = 1402 + (266 - tw) / 2
            d.line((x0, 867, x0 + 14, 881, x0 + 34, 852),
                   fill=mix(BG, BG_DEEP, ac), width=4)
            d.text((x0 + 46, 854), label, font=lf, fill=mix(BG, BG_DEEP, ac))
    return fade_to_bg(im, t, dur, 0.4)


def scene_after(t: float, dur: float) -> Image.Image:
    im = BG_IMAGE.copy()
    d = ImageDraw.Draw(im)
    chrome(im, (SCENES[6]["start"] + t) / TOTAL,
           "The plan is rebuilt, not patched.", "05 / replanned")
    d = ImageDraw.Draw(im)

    a = appear(t, 0.1)
    draw_text(d, (120, 168), "05 / REPLANNED", font("mono", 15), mix(BG, MINT, a),
              tracking=3)
    heading(d, 120, 218, ["The date is right.", "The plan is rebuilt."], 58, alpha=a)

    # old -> new, oversized
    ad = appear(t, 1.3)
    if ad > 0:
        d.text((120, 378), "22 DEC", font=font("semibold", 52), fill=mix(BG, MUTED, ad))
        d.line((120, 401, 340, 401), fill=mix(BG, RED, ad), width=4)
        d.text((370, 386), "→", font=font("regular", 40), fill=mix(BG, MINT, ad))
        d.text((438, 370), "29 DEC", font=font("semibold", 64), fill=mix(BG, MINT, ad))

    # Before / after strips, cut from the real captures.
    ab = appear(t, 2.2)
    if ab > 0:
        draw_text(d, (120, 474), "BEFORE", font("mono", 13), mix(BG, DIM, ab), tracking=3)
        paste(im, _before_strip, 120, 506, shadow=False)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((120, 506, 1580, 644), radius=14, outline=mix(BG, BORDER, ab),
                            width=2)
        d.rounded_rectangle((120, 506, 128, 644), radius=3, fill=mix(BG, RED, ab))
    aa = appear(t, 3.4)
    if aa > 0:
        # A check beside the label, not over the date inside the strip.
        d.ellipse((120, 678, 150, 708), fill=mix(BG, MINT, aa))
        d.line((127, 693, 133, 699, 144, 685), fill=mix(BG, BG_DEEP, aa), width=3)
        draw_text(d, (162, 690), "AFTER", font("mono", 13), mix(BG, MINT, aa), tracking=3)
        paste(im, _after_strip, 120, 718, shadow=False)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((120, 718, 1580, 856), radius=14, outline=mix(BG, MINT, aa),
                            width=2)
        d.rounded_rectangle((120, 718, 128, 856), radius=3, fill=mix(BG, MINT, aa))

    at = appear(t, 4.8)
    if at > 0:
        d.text((120, 894), "The next action is still there.",
               font=font("semibold", 30), fill=mix(BG, TEXT, at))
    return fade_to_bg(im, t, dur)


def scene_worlds(t: float, dur: float) -> Image.Image:
    if t < _tech_start:
        # Crossfade the real Settings screen between the three Worlds.
        if t < 2.6:
            i, j, p = 0, 0, 0.0
        elif t < 3.0:
            i, j, p = 0, 1, ease((t - 2.6) / 0.4)
        elif t < 5.2:
            i, j, p = 1, 1, 0.0
        elif t < 5.6:
            i, j, p = 1, 2, ease((t - 5.2) / 0.4)
        else:
            i, j, p = 2, 2, 0.0
        frame = (_world_frames[i] if i == j
                 else Image.blend(_world_frames[i], _world_frames[j], p))

        im = BG_IMAGE.copy()
        chrome(im, (SCENES[7]["start"] + t) / TOTAL,
               "Same work. Three moods. Light and dark.", "06 / the worlds")
        d = ImageDraw.Draw(im)
        a = appear(t, 0.15)
        draw_text(d, (120, 168), "06 / THE WORLDS", font("mono", 15),
                  mix(BG, MINT, a), tracking=3)
        heading(d, 120, 218, ["Three Worlds.", "One product."], 58, alpha=a)
        para(d, 122, 360, "Campus, Common Room, Grand Line. Each in light and dark.",
             font("regular", 24), MUTED, 500, spacing=1.3, alpha=appear(t, 0.5))

        active = 0 if t < 2.6 else 1 if t < 5.2 else 2
        row_y = 470
        for idx, (_, name, mode, base, accent) in enumerate(WORLD_FILES):
            is_on = idx == active
            if is_on:
                d.rounded_rectangle((120, row_y, 640, row_y + 62), radius=12,
                                    fill=CARD2, outline=BORDER, width=2)
                d.rounded_rectangle((120, row_y, 125, row_y + 62), radius=2, fill=MINT)
            d.text((146, row_y + 8), name, font=font("semibold", 24),
                   fill=TEXT if is_on else MUTED)
            draw_text(d, (146, row_y + 38), mode.upper(), font("mono", 12),
                      MINT if is_on else DIM, tracking=2)
            for k, colour in enumerate((base, accent, (18, 28, 24))):
                cx = 540 + k * 30
                d.ellipse((cx, row_y + 24, cx + 16, row_y + 40),
                          fill=colour if is_on else mix(BG, colour, 0.45),
                          outline=BORDER, width=2)
            row_y += 76

        d.text((120, 716), "One layout. Three palettes.", font=font("regular", 19),
               fill=DIM)

        paste(im, frame, 660, 196)
        return fade_to_bg(im, t, dur, 0.4)

    # Tech slide.
    lt = t - _tech_start
    im = BG_IMAGE.copy()
    d = ImageDraw.Draw(im)
    chrome(im, (SCENES[7]["start"] + t) / TOTAL,
           "The stack behind the replan.", "06 / under the hood")
    d = ImageDraw.Draw(im)
    a = appear(lt, 0.1)
    draw_text(d, (120, 168), "06 / UNDER THE HOOD", font("mono", 15), mix(BG, MINT, a),
              tracking=3)
    heading(d, 120, 218, ["Boring infrastructure.", "Reliable replanning."], 56, alpha=a)

    boxes = [
        (120, 390, 440, "CLIENT", "Next.js 14", "Vercel · App Router",
         "Server components", 0.5),
        (740, 390, 440, "API", "FastAPI", "Render · /api/v1",
         "Planner · radar · auth", 0.8),
        (1360, 390, 440, "DATA", "Postgres 17", "Supabase · Auth · RLS",
         "13 tables, per-user policies", 1.1),
    ]
    for x, y, w, label, title, body, detail, start in boxes:
        aa = appear(lt, start)
        if aa <= 0:
            continue
        d.rounded_rectangle((x, y, x + w, y + 150), radius=16, fill=CARD,
                            outline=mix(BG, BORDER, aa), width=2)
        draw_text(d, (x + 24, y + 20), label, font("mono", 13), mix(BG, MINT, aa),
                  tracking=2)
        d.text((x + 24, y + 48), title, font=font("semibold", 30), fill=mix(BG, TEXT, aa))
        d.text((x + 24, y + 94), body, font=font("regular", 18), fill=mix(BG, MUTED, aa))
        d.text((x + 24, y + 120), detail, font=font("regular", 15), fill=mix(BG, MUTED, aa))

    for x in (596, 1216):
        aa = appear(lt, 1.3)
        d.text((x, 448), "→", font=font("regular", 38), fill=mix(BG, MINT, aa))

    aa = appear(lt, 1.6)
    if aa > 0:
        d.rounded_rectangle((740, 584, 1180, 658), radius=37, fill=CARD2,
                            outline=BORDER, width=2)
        f1, f2 = font("mono", 14), font("regular", 18)
        s1, s2 = "Adaption AI", "one provider protocol"
        w1 = d.textlength(s1, font=f1)
        w2 = d.textlength(s2, font=f2)
        total = w1 + 34 + w2
        x0 = 740 + (440 - total) / 2
        d.text((x0, 607), s1, font=f1, fill=mix(BG, MINT, aa))
        d.ellipse((x0 + w1 + 13, 621, x0 + w1 + 19, 627), fill=mix(BG, MINT, aa))
        d.text((x0 + w1 + 30, 602), s2, font=f2, fill=mix(BG, MUTED, aa))
        d.line((960, 540, 960, 584), fill=mix(BG, BORDER, aa), width=2)

    stats = ["69 offline tests", "Playwright E2E", "RLS on 13 tables", "Vercel + Render"]
    x = 120
    for i, label in enumerate(stats):
        aa = appear(lt, 2.0 + i * 0.12)
        if aa > 0:
            w = chip(d, x, 742, label, font("mono", 14), fill=CARD,
                     outline=mix(BG, BORDER, aa), colour=mix(BG, TEXT, aa))
            x += w + 18

    aq = appear(lt, 2.8)
    if aq > 0:
        d.rectangle((120, 872, 126, 930), fill=mix(BG, MINT, aq))
        d.text((150, 872), "One protocol. Swap the model, not the business logic.",
               font=font("regular", 23), fill=mix(BG, MUTED, aq))
    return fade_to_bg(im, t, dur, 0.4)


def make_qr() -> Image.Image:
    import qrcode
    qr = qrcode.QRCode(box_size=16, border=2,
                       error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data("https://backlog-tawny.vercel.app")
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0D1F1B", back_color="#7EE0B8").convert("RGB")
    return img


_QR = make_qr().resize((300, 300), Image.Resampling.NEAREST)


def scene_close(t: float, dur: float) -> Image.Image:
    im = BG_IMAGE.copy()
    d = ImageDraw.Draw(im)
    a0 = appear(t, 0.1)
    a1 = appear(t, 0.45)
    a2 = appear(t, 0.85)
    a3 = appear(t, 1.4)

    draw_text(d, (130, 150), "TEAM BACKLOG  /  RACK IT UP 2026", font("mono", 15),
              mix(BG, MINT, a0), tracking=3)
    d.text((130, 250), "Your college changes the plan.",
           font=font("semibold", 62), fill=mix(BG, TEXT, a1))
    d.text((130, 345), "Backlog replans it.", font=font("serif", 82),
           fill=mix(BG, MINT, a1))

    d.rounded_rectangle((130, 500, 750, 574), radius=37, fill=CARD, outline=BORDER, width=2)
    d.text((158, 514), "backlog-tawny.vercel.app", font=font("mono", 24),
           fill=mix(BG, TEXT, a2))
    d.text((130, 612), "An academic copilot for college students.",
           font=font("regular", 23), fill=mix(BG, MUTED, a2))
    d.text((130, 668), "github.com/SHADOW-0602/BackLog",
           font=font("mono", 18), fill=mix(BG, MUTED, a2))

    # QR
    if a3 > 0:
        d.rounded_rectangle((1434, 270, 1764, 600), radius=24, fill=MINT)
        qr = _QR.resize((300, 300), Image.Resampling.NEAREST).convert("RGBA")
        im.alpha_composite(qr, (1449, 285))
        d = ImageDraw.Draw(im)
        draw_text(d, (1438, 620), "SCAN TO OPEN", font("mono", 13), mix(BG, MUTED, a3),
                  tracking=3)

    d.rectangle((130, 878, 136, 940), fill=mix(BG, MINT, a2))
    d.text((160, 878), "Built by Kushagra Singh. Live, tested, and open source.",
           font=font("regular", 23), fill=mix(BG, MUTED, a2))
    d.text((130, 944), "Thank you.", font=font("serif", 34), fill=mix(BG, MINT, a3))
    return fade_to_bg(im, t, dur, 0.55)


RENDERERS = {
    "cold": scene_cold,
    "problem": scene_problem,
    "landing": scene_landing,
    "adaption": scene_adaption,
    "today": scene_today,
    "change": scene_change,
    "after": scene_after,
    "worlds": scene_worlds,
    "close": scene_close,
}


def frame_at(time_s: float) -> Image.Image:
    scene = SCENES[-1]
    for s in SCENES:
        if s["start"] <= time_s < s["start"] + s["dur"]:
            scene = s
            break
    local = time_s - scene["start"]
    im = RENDERERS[scene["name"]](local, scene["dur"])
    return im.convert("RGB")


# ---------------------------------------------------------------------------
# audio
# ---------------------------------------------------------------------------

def build_audio(path: Path):
    cmd = ["ffmpeg", "-y"]
    filters = []
    n = 0
    for name, at in VO_AT:
        cmd += ["-i", str(NARRATION / f"{name}.wav")]
        filters.append(
            f"[{n}:a]aresample=48000,adelay={int(round(at * 1000))}:all=1,"
            f"volume=1.0[a{n}]"
        )
        n += 1
    # Three quiet sines make a bed, not a tune.
    for freq, vol in ((110.0, 0.010), (164.81, 0.007), (220.0, 0.005)):
        cmd += ["-f", "lavfi", "-t", f"{TOTAL:.3f}", "-i",
                f"sine=frequency={freq}:sample_rate=48000"]
        filters.append(
            f"[{n}:a]volume={vol},lowpass=f=620,tremolo=f=0.1:d=0.45[amb{n}]"
        )
        n += 1
    voices = "".join(f"[a{i}]" for i in range(len(VO_AT)))
    amb = "".join(f"[amb{i}]" for i in range(len(VO_AT), n))
    filters.append(f"{voices}amix=inputs={len(VO_AT)}:normalize=0[vo]")
    filters.append(f"{amb}amix=inputs={n - len(VO_AT)}:normalize=0,volume=0.55[bed]")
    filters.append(
        f"[vo][bed]amix=inputs=2:normalize=0,apad=whole_dur={TOTAL:.3f},"
        f"afade=t=out:st={TOTAL - 2.2:.3f}:d=2.2,"
        f"loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
    )
    cmd += ["-filter_complex", ";".join(filters), "-map", "[aout]",
            "-ar", "48000", "-ac", "2", "-t", f"{TOTAL:.3f}", str(path)]
    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def render_stills():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    picks = [
        ("00-cold", 0, 2.6),
        ("01-problem", 1, 11.8),
        ("02-landing", 2, 6.0),
        ("03-adaption", 3, 4.0),
        ("04-today", 4, 5.2),
        ("05-change-page", 5, 3.2),
        ("05-change-diff", 5, 10.2),
        ("05-change-approve", 5, 17.2),
        ("06-after", 6, 6.2),
        ("07-worlds-campus", 7, 1.1),
        ("07-worlds-room", 7, 3.7),
        ("07-worlds-grand", 7, 6.8),
        ("07-tech", 7, 12.6),
        ("08-close", 8, 5.2),
    ]
    for name, scene_index, local in picks:
        t = SCENES[scene_index]["start"] + local
        im = frame_at(t)
        im.save(PREVIEW / f"{name}.png")
        print("wrote", PREVIEW / f"{name}.png")


def render_video():
    audio = ROOT / "demo" / "audio-mix.wav"
    print("building audio ...")
    build_audio(audio)
    print("audio", audio.stat().st_size // 1024, "KB")

    frames = int(round(TOTAL * FPS))
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", str(audio),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(OUT),
    ]
    print(f"rendering {frames} frames ({TOTAL:.1f}s) ...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for i in range(frames):
            im = frame_at(i / FPS)
            proc.stdin.write(im.tobytes())
            if i % 120 == 0:
                print(f"  {i / FPS:6.1f}s / {TOTAL:.1f}s", flush=True)
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code:
        raise SystemExit(code)
    print("wrote", OUT, OUT.stat().st_size // (1024 * 1024), "MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    args = ap.parse_args()
    if args.stills:
        render_stills()
    else:
        render_video()
