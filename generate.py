#!/usr/bin/env python3
"""Front-page generator for the news-image-20261204 entry.

Draws a 1024x1024 newspaper front page that sums up the world news of
Friday 4 December 2026. Every letter on the page is typeset with PIL from
real font files (DejaVu), and every picture is a small vector illustration
drawn with PIL primitives, so the output is clean at any size and fully
deterministic: same stories.json in, byte-identical entry.png out.

Usage: python3 generate.py   (writes entry.png beside this file)
"""

import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SIZE = 1024
MARGIN = 36
RIGHT = SIZE - MARGIN  # 988
CONTENT_W = RIGHT - MARGIN  # 952

PAPER = (247, 243, 234)
CARD = (255, 255, 255)
INK = (26, 26, 32)
FAINT = (96, 94, 88)
NAVY = (23, 43, 77)
RED = (176, 32, 40)
GOLD = (206, 152, 32)
EU_BLUE = (0, 51, 153)
ORANGE = (217, 119, 6)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"
SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
SANS = FONT_DIR / "DejaVuSans.ttf"


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def fit_font(draw: ImageDraw.ImageDraw, text: str, path: Path,
             start: int, max_width: int, minimum: int = 18) -> ImageFont.FreeTypeFont:
    """Largest size (stepping down from `start`) at which `text` fits `max_width`."""
    size = start
    while size > minimum:
        f = font(path, size)
        if draw.textlength(text, font=f) <= max_width:
            return f
        size -= 2
    return font(path, minimum)


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont,
         max_width: int) -> list[str]:
    """Greedy word wrap so no line is wider than `max_width`."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if draw.textlength(trial, font=f) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, fill) -> None:
    """A five-pointed star centred on (cx, cy)."""
    pts = []
    for i in range(10):
        radius = r if i % 2 == 0 else r * 0.45
        angle = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    draw.polygon(pts, fill=fill)


# ---------------------------------------------------------------- glyphs
# Each glyph draws one story's small vector illustration inside a box.

def glyph_india(draw: ImageDraw.ImageDraw, box) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(243, 238, 222))
    # Tricolour band across the top of the box.
    band = 26
    stripe = band // 3
    draw.rectangle((x0, y0, x1, y0 + stripe), fill=(255, 153, 51))
    draw.rectangle((x0, y0 + stripe, x1, y0 + 2 * stripe), fill=(255, 255, 255))
    draw.rectangle((x0, y0 + 2 * stripe, x1, y0 + band), fill=(19, 136, 8))
    draw.ellipse((x0 + (x1 - x0) // 2 - 4, y0 + stripe + 1,
                  x0 + (x1 - x0) // 2 + 4, y0 + stripe + 9), fill=NAVY)
    cx = (x0 + x1) // 2
    base = y1 - 18
    col = (38, 52, 84)
    # Steps.
    for i, w in enumerate((190, 168, 146)):
        draw.rectangle((cx - w // 2, base - 10 * i - 10, cx + w // 2, base - 10 * i), fill=col)
    # Columns.
    top = base - 118
    for i in range(6):
        lx = cx - 75 + i * 30
        draw.rectangle((lx, top + 16, lx + 11, base - 30), fill=col)
    # Beam and dome.
    draw.rectangle((cx - 88, top + 4, cx + 88, top + 18), fill=col)
    draw.pieslice((cx - 46, top - 52, cx + 46, top + 6), 180, 360, fill=col)
    draw.line((cx, top - 52, cx, top - 66), fill=col, width=4)
    draw.ellipse((cx - 4, top - 72, cx + 4, top - 64), fill=RED)


def glyph_eu(draw: ImageDraw.ImageDraw, box) -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=10, fill=EU_BLUE)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ring = (x1 - x0) * 0.31
    for i in range(12):
        angle = -math.pi / 2 + i * 2 * math.pi / 12
        star(draw, cx + ring * math.cos(angle), cy + ring * math.sin(angle), 7.5, GOLD)


def glyph_quake(draw: ImageDraw.ImageDraw, box) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(40, 44, 54))
    mid = (y0 + y1) // 2 - 6
    # Seismograph trace: quiet, then one big shock, then aftershock wiggles.
    amps = [2, 3, 2, 4, 3, 2, 3, 26, -30, 20, -12, 6, -4, 3, 5, -3, 2, 3, 2]
    pts = []
    step = (x1 - x0 - 16) / (len(amps) - 1)
    for i, a in enumerate(amps):
        pts.append((x0 + 8 + i * step, mid + a))
    draw.line(pts, fill=(255, 255, 255), width=3, joint="curve")
    # Cracked ground along the bottom.
    gy = y1 - 14
    crack = [(x0 + 6, gy), (x0 + 26, gy - 5), (x0 + 40, gy + 3), (x0 + 52, gy - 8),
             (x0 + 60, gy + 2), (x0 + 74, gy - 4), (x1 - 6, gy + 1)]
    draw.line(crack, fill=RED, width=4, joint="curve")
    draw.line((x0 + 52, gy - 8, x0 + 58, y1 - 2), fill=RED, width=3)


def glyph_elnino(draw: ImageDraw.ImageDraw, box) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(252, 243, 218))
    # Sun with rays, top left.
    sx, sy, sr = x0 + 26, y0 + 26, 14
    for i in range(8):
        angle = i * math.pi / 4
        draw.line((sx + (sr + 3) * math.cos(angle), sy + (sr + 3) * math.sin(angle),
                   sx + (sr + 10) * math.cos(angle), sy + (sr + 10) * math.sin(angle)),
                  fill=ORANGE, width=3)
    draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(240, 140, 20))
    # Thermometer, right side.
    tx = x1 - 30
    draw.rounded_rectangle((tx - 6, y0 + 10, tx + 6, y1 - 26), radius=6,
                           outline=INK, width=3, fill=(255, 255, 255))
    draw.rectangle((tx - 3, y0 + 26, tx + 3, y1 - 24), fill=RED)
    draw.ellipse((tx - 11, y1 - 30, tx + 11, y1 - 8), fill=RED, outline=INK, width=3)
    # Sea waves along the bottom.
    for row, yy in enumerate((y1 - 18, y1 - 9)):
        pts = []
        for px in range(x0 + 4, x1 - 40, 4):
            pts.append((px, yy + 3 * math.sin((px - x0) / 9.0 + row * 1.7)))
        draw.line(pts, fill=(30, 110, 200), width=3)


def glyph_nvidia(draw: ImageDraw.ImageDraw, box) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(238, 240, 244))
    # Capitol dome and steps, left.
    draw.pieslice((x0 + 8, y0 + 16, x0 + 52, y0 + 52), 180, 360, fill=NAVY)
    draw.line((x0 + 30, y0 + 14, x0 + 30, y0 + 24), fill=NAVY, width=3)
    draw.rectangle((x0 + 6, y0 + 50, x0 + 54, y0 + 56), fill=NAVY)
    for i in range(4):
        lx = x0 + 10 + i * 11
        draw.rectangle((lx, y0 + 56, lx + 5, y0 + 72), fill=NAVY)
    draw.rectangle((x0 + 4, y0 + 72, x0 + 56, y0 + 78), fill=NAVY)
    # AI chip, front right.
    chip = (x0 + 48, y0 + 40, x0 + 84, y0 + 76)
    for i in range(3):
        py = y0 + 46 + i * 12
        draw.line((chip[0] - 6, py, chip[0], py), fill=INK, width=3)
        draw.line((chip[2], py, chip[2] + 6, py), fill=INK, width=3)
        px = x0 + 54 + i * 12
        draw.line((px, chip[1] - 6, px, chip[1]), fill=INK, width=3)
        draw.line((px, chip[3], px, chip[3] + 5), fill=INK, width=3)
    draw.rectangle(chip, fill=(24, 24, 28))
    f = font(SANS_BOLD, 17)
    draw.text(((chip[0] + chip[2]) / 2, (chip[1] + chip[3]) / 2), "AI",
              font=f, fill=(255, 255, 255), anchor="mm")


def glyph_chess(draw: ImageDraw.ImageDraw, box) -> None:
    x0, y0, x1, y1 = box
    cell = (x1 - x0) // 4
    for r in range(4):
        for c in range(4):
            fill = (240, 236, 224) if (r + c) % 2 == 0 else (30, 30, 34)
            draw.rectangle((x0 + c * cell, y0 + r * cell,
                            x0 + (c + 1) * cell, y0 + (r + 1) * cell), fill=fill)
    draw.rectangle(box, outline=INK, width=2)
    # King piece standing over the board.
    cx = (x0 + x1) // 2
    base = y1 - 8
    draw.rectangle((cx - 15, base - 10, cx + 15, base), fill=GOLD, outline=INK, width=2)
    draw.polygon([(cx - 10, base - 10), (cx + 10, base - 10),
                  (cx + 5, base - 34), (cx - 5, base - 34)], fill=GOLD, outline=INK)
    draw.rectangle((cx - 9, base - 42, cx + 9, base - 34), fill=GOLD, outline=INK, width=2)
    draw.rectangle((cx - 2, base - 54, cx + 2, base - 42), fill=GOLD, outline=INK, width=2)
    draw.rectangle((cx - 6, base - 50, cx + 6, base - 46), fill=GOLD, outline=INK, width=2)


GLYPHS = {
    "india": glyph_india,
    "eu": glyph_eu,
    "quake": glyph_quake,
    "elnino": glyph_elnino,
    "nvidia": glyph_nvidia,
    "chess": glyph_chess,
}

BAND_COLORS = {"eu": EU_BLUE, "quake": RED, "elnino": ORANGE, "nvidia": NAVY}


# ---------------------------------------------------------------- panels

def masthead(draw: ImageDraw.ImageDraw, paper_name: str, date_line: str) -> None:
    draw.line((MARGIN, 18, RIGHT, 18), fill=INK, width=3)
    draw.line((MARGIN, 25, RIGHT, 25), fill=INK, width=1)
    small = font(SANS_BOLD, 18)
    draw.text((MARGIN, 32), "WORLD EDITION", font=small, fill=INK, anchor="la")
    draw.text((RIGHT, 32), "ONE DAY — ONE PICTURE", font=small, fill=INK, anchor="ra")
    f = fit_font(draw, paper_name, SERIF_BOLD, 62, CONTENT_W)
    draw.text((SIZE // 2, 46), paper_name, font=f, fill=INK, anchor="ma")
    draw.line((MARGIN, 114, RIGHT, 114), fill=INK, width=3)
    draw.line((MARGIN, 120, RIGHT, 120), fill=INK, width=1)
    # The date band: the day, named as large as the page allows.
    draw.rectangle((MARGIN, 128, RIGHT, 186), fill=NAVY)
    f = fit_font(draw, date_line, SANS_BOLD, 50, CONTENT_W - 40)
    draw.text((SIZE // 2, 157), date_line, font=f, fill=(255, 255, 255), anchor="mm")
    draw.rectangle((MARGIN, 192, RIGHT, 197), fill=RED)


def lead_panel(draw: ImageDraw.ImageDraw, story: dict) -> None:
    x0, y0, x1, y1 = MARGIN, 210, RIGHT, 462
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    box = (x0 + 14, y0 + 14, x0 + 262, y1 - 14)
    GLYPHS[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=2)
    tx = x0 + 286
    tw = x1 - tx - 16
    draw.text((tx, y0 + 16), story["kicker"], font=font(SANS_BOLD, 23),
              fill=RED, anchor="la")
    # Largest headline size whose wrap still fits the panel in two lines.
    hf = font(SERIF_BOLD, 40)
    lines: list[str] = []
    for size in (47, 44, 42, 40, 38, 36):
        hf = font(SERIF_BOLD, size)
        lines = wrap(draw, story["headline"], hf, tw)
        if len(lines) <= 2:
            break
    y = y0 + 52
    for line in lines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 9
    lf = font(SANS, 25)
    y += 8
    for line in wrap(draw, story["label"], lf, tw)[:3]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 32


def grid_panel(draw: ImageDraw.ImageDraw, story: dict, x0: int, y0: int) -> None:
    x1, y1 = x0 + 466, y0 + 186
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    band = BAND_COLORS[story["id"]]
    draw.rectangle((x0, y0, x1, y0 + 30), fill=band)
    draw.text((x0 + 12, y0 + 15), story["kicker"], font=font(SANS_BOLD, 19),
              fill=(255, 255, 255), anchor="lm")
    box = (x0 + 12, y0 + 44, x0 + 104, y0 + 136)
    GLYPHS[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=1)
    tx = x0 + 116
    tw = x1 - tx - 12
    # Largest headline size whose wrap still fits the cell in two lines.
    hf = font(SERIF_BOLD, 24)
    hlines: list[str] = []
    for size in (28, 27, 26, 25, 24):
        hf = font(SERIF_BOLD, size)
        hlines = wrap(draw, story["headline"], hf, tw)
        if len(hlines) <= 2:
            break
    y = y0 + 40
    for line in hlines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 6
    lf = font(SANS, 20)
    y += 4
    for line in wrap(draw, story["label"], lf, tw)[:3]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 25


def sport_strip(draw: ImageDraw.ImageDraw, story: dict) -> None:
    x0, y0, x1, y1 = MARGIN, 866, RIGHT, 962
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    box = (x0 + 12, y0 + 10, x0 + 88, y0 + 86)
    GLYPHS[story["id"]](draw, box)
    tx = x0 + 112
    tw = x1 - tx - 14
    kf = font(SANS_BOLD, 18)
    draw.text((tx, y0 + 10), story["kicker"], font=kf, fill=RED, anchor="la")
    # Headline sits on the kicker's line, starting after it, sized to fit.
    hx = tx + draw.textlength(story["kicker"], font=kf) + 18
    hf = fit_font(draw, story["headline"], SERIF_BOLD, 27, x1 - hx - 12, minimum=20)
    draw.text((hx, y0 + 6), story["headline"], font=hf, fill=INK, anchor="la")
    lf = font(SANS, 20)
    y = y0 + 46
    for line in wrap(draw, story["label"], lf, tw)[:2]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 24


def footer(draw: ImageDraw.ImageDraw) -> None:
    draw.line((MARGIN, 976, RIGHT, 976), fill=INK, width=1)
    f = font(SANS, 17)
    draw.text((SIZE // 2, 986),
              "Compiled from wire and press reports of Friday 4 December 2026",
              font=f, fill=FAINT, anchor="ma")


def render(data: dict) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE), PAPER)
    draw = ImageDraw.Draw(img)
    masthead(draw, data["paper"], data["date_line"])
    stories = {s["slot"]: s for s in data["stories"] if s["slot"] != "grid"}
    grid = [s for s in data["stories"] if s["slot"] == "grid"]
    lead_panel(draw, stories["lead"])
    positions = [(MARGIN, 474), (522, 474), (MARGIN, 672), (522, 672)]
    for story, (gx, gy) in zip(grid, positions):
        grid_panel(draw, story, gx, gy)
    sport_strip(draw, stories["strip"])
    footer(draw)
    return img


def main() -> None:
    data = json.loads((HERE / "stories.json").read_text(encoding="utf-8"))
    img = render(data)
    out = HERE / "entry.png"
    img.save(out, format="PNG")
    raw = out.read_bytes()
    print(f"entry.png: {len(raw)} bytes, sha256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == "__main__":
    main()
