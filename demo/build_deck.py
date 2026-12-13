"""Build the Backlog submission deck from the Rack It Up 2026 template.

The template's header, footer, logos and event branding stay untouched.
Only the body content is replaced.

Usage: python demo/build_deck.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
ASSETS = DEMO / "assets"
OUT = DEMO / "Backlog-RackItUp-2026.pptx"
TEMPLATE = Path(os.environ.get(
    "BACKLOG_TEMPLATE",
    r"C:\Users\kusha\Downloads\6b16e6c942c78_rackitup-2026-ppt-template.pptx",
))

# Palette sampled from the template.
BG = RGBColor(0x0D, 0x1F, 0x1B)
CARD = RGBColor(0x15, 0x2C, 0x26)
CARD2 = RGBColor(0x19, 0x30, 0x2A)
BORDER = RGBColor(0x2A, 0x48, 0x40)
ACCENT = RGBColor(0x7E, 0xE0, 0xB8)
ACCENT_DARK = RGBColor(0x2C, 0x6B, 0x5E)
TEXT = RGBColor(0xF3, 0xF3, 0xEE)
MUTED = RGBColor(0xA9, 0xBF, 0xB7)
DIM = RGBColor(0x6D, 0x86, 0x7E)

FONT = "Inter"
FONT_BOLD = "Inter SemiBold"
MONO = "JetBrains Mono"
DISPLAY = "Fraunces SemiBold"


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def shape(slide, kind, x, y, w, h, fill=None, line=None, line_w=0.75, radius=None):
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_w)
    sh.shadow.inherit = False
    return sh


def rect(slide, x, y, w, h, fill, line=None):
    return shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=fill, line=line)


def card(slide, x, y, w, h, fill=CARD, line=BORDER, radius=0.055):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
                 fill=fill, line=line, radius=radius)


def text(slide, x, y, w, h, s, size=12, color=MUTED, font=FONT,
         bold=False, italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         spacing=1.0, caps=False, margins=(0, 0, 0, 0)):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Inches(m) for m in margins]
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = s.upper() if caps else s
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def rich(slide, x, y, w, h, runs, size=12, font=FONT, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.0):
    """runs = [(text, color, bold), ...] in one paragraph."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    for s, color, bold in runs:
        r = p.add_run()
        r.text = s
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def notes(slide, body):
    slide.notes_slide.notes_text_frame.text = body


def find(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(name)


def remove(slide, name):
    for sh in list(slide.shapes):
        if sh.name == name:
            sh._element.getparent().remove(sh._element)


def chip(slide, x, y, w, label, size=9):
    s = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, 0.30,
              fill=CARD2, line=BORDER, radius=0.28)
    tf = s.text_frame
    tf.clear()
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.10)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = MONO
    r.font.size = Pt(size)
    r.font.color.rgb = TEXT


# --------------------------------------------------------------------------
# image framing (browser-chrome cards)
# --------------------------------------------------------------------------

def _font(path_candidates, size):
    for path in path_candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def frame_shot(src: Path, dst: Path, url: str, crop_16_10=False, width=1600):
    im = Image.open(src).convert("RGBA")
    if crop_16_10:
        target = 16 / 10
        w, h = im.size
        if w / h > target:
            new_w = int(h * target)
            im = im.crop(((w - new_w) // 2, 0, (w + new_w) // 2, h))
        elif w / h < target:
            new_h = int(w / target)
            im = im.crop((0, 0, w, new_h))
    im = im.resize((width, int(width * im.height / im.width)), Image.Resampling.LANCZOS)

    bar = 54
    out = Image.new("RGBA", (width, im.height + bar), (0, 0, 0, 0))
    # rounded mask for the whole card
    mask = Image.new("L", out.size, 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, out.width - 1, out.height - 1), radius=22, fill=255)
    body = Image.new("RGBA", out.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.rectangle((0, 0, width, bar), fill=(0x15, 0x2C, 0x26, 255))
    bd.rectangle((0, bar, width, out.height), fill=(0xF7, 0xF7, 0xFA, 255))
    body.alpha_composite(im, (0, bar))
    # dots
    for i, cx in enumerate((26, 46, 66)):
        bd.ellipse((cx - 5, bar // 2 - 5, cx + 5, bar // 2 + 5), fill=(0x2A, 0x48, 0x40, 255))
    # url
    mono = _font([r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\cour.ttf"], 17)
    tw = bd.textlength(url, font=mono)
    bd.text(((width - tw) / 2, 16), url, font=mono, fill=(0xA9, 0xBF, 0xB7, 255))
    # border
    bd.rounded_rectangle((0, 0, width - 1, out.height - 1), radius=22,
                         outline=(0x2A, 0x48, 0x40, 255), width=2)
    out.alpha_composite(body)
    out.putalpha(mask)
    out.save(dst)


def make_qr(dst: Path, url: str):
    import qrcode
    qr = qrcode.QRCode(box_size=12, border=2,
                       error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0D1F1B", back_color="#7EE0B8").convert("RGBA")
    img.save(dst)


# --------------------------------------------------------------------------
# slide builders
# --------------------------------------------------------------------------

def cover(prs):
    s = prs.slides[0]

    # Big title becomes the project, while the event branding stays in the header.
    t = find(s, "TextBox 13")
    tf = t.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = "Backlog"
    r.font.name = FONT_BOLD
    r.font.size = Pt(56)
    r.font.color.rgb = TEXT

    t = find(s, "TextBox 14")
    t.text_frame.clear()
    p = t.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "An academic copilot for college students."
    r.font.name = FONT
    r.font.size = Pt(16)
    r.font.color.rgb = MUTED

    values = [
        ("TextBox 17", "Backlog"),
        ("TextBox 19", "Team Backlog"),
        ("TextBox 21", "Kushagra Singh"),
        ("TextBox 23", "Kushagra Singh"),
        ("TextBox 25", "Education & student productivity"),
        ("TextBox 27", "None"),
    ]
    # Labels sit at 4.08, 4.49, 4.90, 5.31, 5.72, 6.13; rules 0.30 below.
    ys = [4.08, 4.49, 4.90, 5.31, 5.72, 6.13]
    for (name, value), y in zip(values, ys):
        find(s, name).text_frame.paragraphs[0].runs[0].font.size = Pt(13)
        text(s, 3.72, y + 0.015, 3.5, 0.28, value, size=10.5, color=TEXT,
             font=FONT_BOLD, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "Backlog is an academic copilot for college students. The semester is "
             "living: syllabi, notices and exam dates change. Backlog keeps the plan "
             "accurate instead of pretending it is fixed. Live app and code are in the "
             "submission.")


def problem(prs):
    s = prs.slides[1]
    remove(s, "TextBox 15")

    text(s, 1.05, 2.86, 10.9, 0.25, "THE PROBLEM", size=9, color=ACCENT, font=MONO, caps=True)
    text(s, 1.05, 3.10, 11.2, 0.38,
         "A plan is only useful until the college changes something.",
         size=19, color=TEXT, font=FONT_BOLD)

    cols = [
        ("01 / THE PLAN IS A GUESS",
         "Syllabus PDFs, notices and dates arrive in different places. A plan made in "
         "week one is stale by week four."),
        ("02 / THE TOOLS DON'T RE-CHECK",
         "Calendars store events. Drive stores PDFs. Chatbots answer questions. None of "
         "them re-derive the plan when a notice lands."),
        ("03 / THE COST IS A BACKLOG",
         "One missed change means a moved exam, a missed assignment, or a subject you "
         "have to clear later."),
    ]
    xs = [1.05, 4.75, 8.45]
    for x, (head, body) in zip(xs, cols):
        text(s, x, 3.62, 3.35, 0.25, head, size=8.5, color=ACCENT, font=MONO, caps=True)
        text(s, x, 3.90, 3.35, 1.75, body, size=11.5, color=MUTED, spacing=1.14)

    for x in (4.53, 8.23):
        rect(s, x, 3.62, 0.012, 2.05, BORDER)

    # The actual failure, as a three-point timeline.
    rect(s, 1.05, 5.56, 10.85, 0.012, BORDER)
    timeline = [
        ("WEEK 1", "Plan made from the syllabus"),
        ("WEEK 4", "Notice moves the mid-sem"),
        ("WEEK 5", "The plan is fiction"),
    ]
    for x, (when, what) in zip((1.05, 4.75, 8.45), timeline):
        shape(s, MSO_SHAPE.OVAL, x + 0.04, 5.50, 0.13, 0.13, fill=ACCENT, line=None)
        text(s, x + 0.26, 5.34, 3.05, 0.22, when, size=8, color=ACCENT, font=MONO, caps=True)
        text(s, x + 0.26, 5.62, 3.05, 0.30, what, size=10.5, color=MUTED)

    rich(s, 1.05, 6.12, 11.2, 0.32, [
        ("One missed notice is all it takes to turn a plan into a backlog.", ACCENT, True),
    ], size=12)

    notes(s, "Every planner assumes the syllabus is static. In reality a notice can move "
             "an exam or add an assignment. Students reconcile that by hand across PDFs, "
             "calendars and chat. One missed change becomes a backlog - the subject you "
             "have to clear later.")


def solution(prs):
    s = prs.slides[2]
    remove(s, "TextBox 15")

    text(s, 1.05, 2.84, 11.0, 0.24, "THE SOLUTION", size=9, color=ACCENT, font=MONO, caps=True)
    text(s, 1.05, 3.06, 11.3, 0.30,
         "AI does the extraction. You keep the final say. The plan is re-derived, not patched.",
         size=12.5, color=TEXT, font=FONT_BOLD)

    top = [
        ("01 / UPLOAD", "Syllabus, past paper or notice"),
        ("02 / EXTRACT", "Units, topics, dates and page numbers"),
        ("03 / CONFIRM", "Only approved data becomes the plan"),
        ("04 / PLAN", "Tasks that fit real availability"),
    ]
    bottom = [
        ("05 / NOTICE", "Paste or upload it"),
        ("06 / MATCH", "Found inside your existing plan"),
        ("07 / DIFF", "Old to new, with the source quote"),
        ("08 / APPROVE", "You approve; the plan replans"),
    ]

    def row(items, y, label):
        text(s, 1.05, y, 4.3, 0.22, label, size=8.5, color=ACCENT, font=MONO, caps=True)
        nx = 1.05
        for i, (head, body) in enumerate(items):
            card(s, nx, y + 0.24, 2.55, 0.94, fill=CARD2, line=BORDER, radius=0.08)
            text(s, nx + 0.14, y + 0.33, 2.27, 0.22, head, size=8, color=ACCENT, font=MONO, caps=True)
            text(s, nx + 0.14, y + 0.55, 2.27, 0.52, body, size=9.3, color=TEXT, spacing=1.02)
            if i < 3:
                text(s, nx + 2.60, y + 0.55, 0.30, 0.30, "\u2192", size=14, color=ACCENT,
                     font=MONO, align=PP_ALIGN.CENTER)
            nx += 2.87

    row(top, 3.42, "A PLAN YOU CAN TRUST")
    row(bottom, 4.82, "WHEN SOMETHING CHANGES")

    rich(s, 1.05, 6.14, 11.2, 0.30, [
        ("Existing tools store the semester. ", MUTED, False),
        ("Backlog re-checks it.", ACCENT, True),
    ], size=12)

    notes(s, "Upload a syllabus or notice. The model extracts units, topics and dates with "
             "page citations. Nothing becomes the plan until the student confirms it. When "
             "a new notice arrives, Change Radar matches it to the existing event, shows old "
             "versus new with the source quote, and waits for approval. Then the plan "
             "re-derives around the change.")


def live_demo(prs):
    s = prs.slides[3]
    remove(s, "TextBox 15")
    for name in ("TextBox 17", "TextBox 18", "TextBox 20", "TextBox 22",
                 "Rectangle 19", "Rectangle 21", "Rectangle 23"):
        remove(s, name)

    frame_shot(ASSETS / "today-before.png", ASSETS / "frame-today.png",
               "backlog-tawny.vercel.app/today", crop_16_10=True)

    text(s, 1.00, 2.88, 3.1, 0.22, "TODAY", size=8.5, color=ACCENT, font=MONO, caps=True)
    s.shapes.add_picture(str(ASSETS / "frame-today.png"), Inches(1.00), Inches(3.10), width=Inches(3.45))
    text(s, 1.00, 5.38, 3.45, 0.42,
         "One next action. Three real deadlines.", size=9, color=MUTED, spacing=1.05)

    # Change Radar, typeset from the live diff so it stays legible at deck size.
    text(s, 4.78, 2.88, 2.95, 0.22, "CHANGE RADAR", size=8.5, color=ACCENT, font=MONO, caps=True)
    chip(s, 4.78, 3.14, 1.02, "RESCHEDULE", size=7.6)
    chip(s, 5.88, 3.14, 0.82, "90% MATCH", size=7.6)

    text(s, 4.78, 3.58, 2.95, 0.26, "Mid Semester Examination", size=12.5,
         color=TEXT, font=FONT_BOLD)
    text(s, 4.78, 3.86, 2.95, 0.24, "CS201 Data Structures and Algorithms", size=8.2,
         color=MUTED)
    rich(s, 4.78, 4.12, 2.95, 0.40, [
        ("22 Dec", MUTED, True),
        ("  \u2192  ", ACCENT, True),
        ("29 Dec", ACCENT, True),
    ], size=19, font=FONT_BOLD)
    text(s, 4.78, 4.60, 2.95, 0.72,
         "\u201cThe mid-semester examination \u2026 has been rescheduled from "
         "22 December 2026 to 29 December 2026.\u201d",
         size=8.2, color=MUTED, italic=True, spacing=1.08)

    card(s, 4.78, 5.44, 2.95, 0.58, fill=CARD2, line=ACCENT_DARK, radius=0.10)
    text(s, 4.90, 5.54, 2.72, 0.38,
         "Nothing is auto-applied. The student approves.", size=8.6, color=ACCENT,
         font=FONT_BOLD, spacing=1.02)

    text(s, 1.00, 6.10, 6.70, 0.30,
         "1  Open Today   \u2192   2  Paste the notice   \u2192   3  Approve & replan",
         size=7.8, color=MUTED, font=MONO)

    # links card
    text(s, 8.65, 2.95, 3.2, 0.22, "PROJECT LINKS", size=9, color=ACCENT, font=MONO, caps=True)

    def link(label, value, y, value_size=10.2):
        text(s, 8.65, y, 3.55, 0.22, label, size=8, color=DIM, font=MONO, caps=True)
        text(s, 8.65, y + 0.20, 3.55, 0.30, value, size=value_size, color=TEXT, font=FONT_BOLD)

    link("LIVE APP", "backlog-tawny.vercel.app", 3.42, 10.5)
    link("CODE", "github.com/SHADOW-0602/BackLog", 4.15, 9.6)
    link("DEMO VIDEO", "Backlog-Demo.mp4  /  1:36", 4.88, 9.8)

    qr = ASSETS / "qr-live.png"
    make_qr(qr, "https://backlog-tawny.vercel.app")
    s.shapes.add_picture(str(qr), Inches(8.65), Inches(5.63), width=Inches(0.92))
    text(s, 9.72, 5.72, 2.5, 0.42, "Scan to open\nthe live app", size=8.5, color=MUTED, spacing=1.05)

    notes(s, "Here is the live app. Today gives one next action. Paste a real notice into "
             "Change Radar: it finds the mid-sem, shows 22 December to 29 December with a "
             "90 percent match and the quote, and asks to approve. The plan replans; nothing "
             "is auto-applied.")


def tech(prs):
    s = prs.slides[4]
    remove(s, "TextBox 15")

    text(s, 1.05, 2.84, 11.0, 0.22, "ARCHITECTURE", size=9, color=ACCENT, font=MONO, caps=True)

    boxes = [
        (1.05, 2.95, 2.85,
         "CLIENT", "Next.js 14", "Vercel · App Router"),
        (4.55, 2.95, 3.25,
         "API", "FastAPI", "Render · /api/v1"),
        (8.45, 2.95, 3.55,
         "DATA", "PostgreSQL 17", "Supabase · Auth · private Storage"),
    ]
    for x, y, w, head, title, body in boxes:
        card(s, x, y, w, 1.18, fill=CARD2, line=BORDER, radius=0.08)
        text(s, x + 0.16, y + 0.13, w - 0.3, 0.2, head, size=8, color=ACCENT, font=MONO, caps=True)
        text(s, x + 0.16, y + 0.37, w - 0.3, 0.28, title, size=14, color=TEXT, font=FONT_BOLD)
        text(s, x + 0.16, y + 0.70, w - 0.3, 0.32, body, size=8.8, color=MUTED, spacing=1.02)

    for x in (3.98, 8.05):
        text(s, x, 3.38, 0.40, 0.30, "\u2192", size=15, color=ACCENT, font=MONO, align=PP_ALIGN.CENTER)

    # AI provider under the API, connected with a dashed line.
    card(s, 4.55, 4.27, 3.25, 0.50, fill=CARD2, line=BORDER, radius=0.14)
    rich(s, 4.70, 4.35, 2.95, 0.32, [
        ("NVIDIA NIM", ACCENT, True),
        ("  ·  one provider protocol", MUTED, False),
    ], size=8.8)
    rect(s, 6.16, 4.15, 0.012, 0.10, ACCENT_DARK)

    text(s, 1.05, 5.02, 2.0, 0.22, "STACK", size=8.5, color=ACCENT, font=MONO, caps=True)
    labels = ["Next.js 14", "TypeScript", "Tailwind", "FastAPI", "PostgreSQL 17", "NVIDIA NIM"]
    x = 1.02
    for label in labels:
        w = 0.30 + len(label) * 0.078
        chip(s, x, 5.25, w, label)
        x += w + 0.12

    rich(s, 1.05, 5.73, 11.3, 0.42, [
        ("Supabase Auth + Storage + RLS", TEXT, True),
        ("   ·   49 policies on 13 student-owned tables   ·   pgvector   ·   "
         "69 offline tests   ·   Playwright E2E", MUTED, False),
    ], size=9, spacing=1.05)

    rich(s, 1.05, 6.22, 11.3, 0.34, [
        ("PARTNER TOOLS   ", ACCENT, True),
        ("Unstop / Rack'Em for the event. No sponsor API at runtime - the model can be "
         "swapped without touching business logic.", MUTED, False),
    ], size=8.6, spacing=1.05)

    notes(s, "Next.js on Vercel, FastAPI on Render, Supabase Postgres with RLS, and NVIDIA "
             "NIM behind one provider protocol. Authorization is checked twice: JWT on the "
             "route and RLS in the database. The queue drains on upload and on demand, so the "
             "free tier works.")


def impact(prs):
    s = prs.slides[5]
    remove(s, "TextBox 15")

    text(s, 1.05, 2.84, 11.0, 0.22, "WHY IT HOLDS", size=9, color=ACCENT, font=MONO, caps=True)

    cols = [
        ("01 / PRACTICAL NOW", [
            "Live on Vercel + Render",
            "Supabase auth, storage and RLS",
            "69 offline tests, ruff clean",
            "41/41 production checks",
        ]),
        ("02 / IMPACT", [
            "A moved exam is caught before it becomes a missed exam.",
            "One plan stays trustworthy all semester.",
            "The college keeps its LMS; no migration.",
        ]),
        ("03 / WHAT'S NEXT", [
            "Focus sessions that persist",
            "College notice feeds",
            "Mobile PWA and shared plans",
        ]),
    ]
    xs = [1.05, 4.75, 8.45]
    for x, (head, items) in zip(xs, cols):
        text(s, x, 3.28, 3.35, 0.24, head, size=8.5, color=ACCENT, font=MONO, caps=True)
        yy = 3.58
        for item in items:
            text(s, x, yy, 0.14, 0.25, "\u25b8", size=8, color=ACCENT, font=MONO)
            text(s, x + 0.20, yy - 0.02, 3.10, 0.62, item, size=10.2, color=MUTED, spacing=1.08)
            yy += 0.55

    for x in (4.53, 8.23):
        rect(s, x, 3.28, 0.012, 2.12, BORDER)

    card(s, 1.05, 5.55, 11.3, 0.90, fill=CARD2, line=ACCENT, radius=0.10)
    rich(s, 1.30, 5.78, 10.8, 0.46, [
        ("Your college changes the plan. ", TEXT, True),
        ("Backlog replans it.", ACCENT, True),
    ], size=20)

    notes(s, "It is practical now: live, tested, and deployable on free tiers. The impact is "
             "a plan a student can trust when the college changes something. Next: persistent "
             "Focus sessions, college notice feeds, and a mobile PWA.")


def thanks(prs):
    s = prs.slides[6]
    t = find(s, "TextBox 13")
    tf = t.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "Team Backlog   ·   backlog-tawny.vercel.app   ·   kushagra.singh0602@gmail.com"
    r.font.name = FONT
    r.font.size = Pt(14)
    r.font.color.rgb = MUTED

    text(s, 0.7, 3.92, 11.93, 0.36,
         "Your college changes the plan. Backlog replans it.",
         size=14, color=ACCENT, font=FONT_BOLD, align=PP_ALIGN.CENTER)

    notes(s, "Thank you. The live app and the repository are in the submission. Your college "
             "changes the plan. Backlog replans it.")


def delete_slide(prs, index):
    xml_slides = prs.slides._sldIdLst
    slides = list(xml_slides)
    rId = slides[index].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
    prs.part.drop_rel(rId)
    xml_slides.remove(slides[index])


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main():
    if not TEMPLATE.exists():
        raise SystemExit(f"Template missing: {TEMPLATE}")
    if not (ASSETS / "change-radar-card.png").exists():
        raise SystemExit("Run the screenshot capture first: demo/assets/change-radar-card.png")

    prs = Presentation(str(TEMPLATE))

    cover(prs)
    problem(prs)
    solution(prs)
    live_demo(prs)
    tech(prs)
    impact(prs)
    thanks(prs)

    # The template's instructions slide is explicitly marked "delete before upload".
    delete_slide(prs, 7)

    prs.save(str(OUT))
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
