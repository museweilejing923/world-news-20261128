#!/usr/bin/env python3
"""Build the 28 November 2026 world-news front page, full manga edition.

Renders entry.png (1024x1024) from the manga illustrations in manga/.
Pure Pillow. Run with: python3 build_image.py
"""

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MANGA = HERE / "manga"

W = H = 1024
MARGIN = 28
CW = W - 2 * MARGIN  # 968

BG = (250, 247, 242)       # warm paper
NAVY = (27, 42, 74)
RED = (192, 57, 43)
TEAL = (14, 124, 123)
INK = (20, 20, 20)
GRAY = (110, 105, 95)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
F_BOLD = str(FONT_DIR / "DejaVuSans-Bold.ttf")
F_REG = str(FONT_DIR / "DejaVuSans.ttf")


def font(size, bold=False):
    return ImageFont.truetype(F_BOLD if bold else F_REG, size)


def wrap(d, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if d.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit(d, text, fnt, max_w, max_lines, what):
    """Wrap text; raise instead of silently truncating if it overflows."""
    lines = wrap(d, text, fnt, max_w)
    if len(lines) > max_lines:
        raise ValueError(
            f"{what} does not fit: {len(lines)} lines > {max_lines}: {text!r}"
        )
    return lines


def cover_crop(img, tw, th, fx=0.5, fy=0.5):
    """Crop to the target aspect around the focus point, then resize."""
    sw, sh = img.size
    target = tw / th
    if sw / sh > target:  # too wide: crop width
        cw, ch = int(sh * target), sh
        x0 = min(max(int((sw - cw) * fx), 0), sw - cw)
        y0 = 0
    else:  # too tall: crop height
        cw, ch = sw, int(sw / target)
        x0 = 0
        y0 = min(max(int((sh - ch) * fy), 0), sh - ch)
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((tw, th), Image.LANCZOS)


def rounded_mask(size, radius, top_only=False):
    w, h = size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    if top_only:
        d.rectangle([0, h - radius, w - 1, h - 1], fill=255)
    return mask


def paste_rounded(page, img, box, radius, top_only=False):
    page.paste(img, box, rounded_mask(img.size, radius, top_only))


def split_also_today(path):
    """Split the 3-panel ALSO TODAY strip into its panels.

    The strip is three square manga panels separated by thick black
    vertical gutters. A gutter column is near-black at the top, middle
    and bottom of the strip, which the artwork alone is not.
    """
    img = Image.open(path).convert("RGB")
    w, h = img.size
    gray = img.convert("L")
    px = gray.load()
    ys = (h // 4, h // 2, 3 * h // 4)
    black = [all(px[x, y] < 40 for y in ys) for x in range(w)]
    runs, start = [], None
    for x, b in enumerate(black):
        if b and start is None:
            start = x
        elif not b and start is not None:
            runs.append((start, x - 1))
            start = None
    if start is not None:
        runs.append((start, w - 1))
    gutters = sorted(
        sorted((r for r in runs if r[1] - r[0] + 1 >= 6),
               key=lambda r: r[1] - r[0], reverse=True)[:2]
    )
    if len(gutters) != 2:
        raise ValueError(f"expected 2 gutters, found {gutters}")
    print("also_today gutters:", gutters)
    inset = 4
    panels, x0 = [], 0
    for gs, ge in gutters:
        panels.append(img.crop((x0 + inset, 0, gs - inset, h)))
        x0 = ge + 1
    panels.append(img.crop((x0 + inset, 0, w - inset, h)))
    for i, p in enumerate(panels):
        print(f"also_today panel {i}: {p.size}")
    return panels


def build():
    page = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(page)

    # ---- 1. Masthead ----
    d.text((W // 2, 16), "WORLD NEWS", font=font(56, bold=True),
           fill=NAVY, anchor="ma")
    d.text((W // 2, 80), "SATURDAY, 28 NOVEMBER 2026",
           font=font(20, bold=True), fill=RED, anchor="ma")
    d.line([(MARGIN, 110), (W - MARGIN, 110)], fill=INK, width=2)

    # ---- 2. Afghanistan lead: hero left, text right ----
    hero = cover_crop(Image.open(MANGA / "afghanistan.jpg"),
                      460, 220, fx=0.5, fy=0.5)
    paste_rounded(page, hero, (MARGIN, 122), 12, top_only=True)

    rx, rw = 508, W - MARGIN - 508  # right column: x=508, width 488
    d.text((rx, 122), "TOP STORY · AFGHANISTAN", font=font(17, bold=True),
           fill=RED, anchor="la")
    head = fit(d, "Blast beside Afghan school kills 7", font(34, bold=True),
               rw, 2, "lead headline")
    y = 148
    for line in head:
        d.text((rx, y), line, font=font(34, bold=True), fill=NAVY, anchor="la")
        y += 40
    body = fit(d, "A blast at a depot beside a middle school in Kunar kills "
                  "seven students and injures 97.", font(17),
               rw, 2, "lead body")
    y = 234
    for line in body:
        d.text((rx, y), line, font=font(17), fill=NAVY, anchor="la")
        y += 22
    # Stat: big 7, label to its right, 97 injured under the label.
    d.text((rx, 288), "7", font=font(60, bold=True), fill=RED, anchor="la")
    d.text((rx + 70, 296), "STUDENTS KILLED", font=font(18, bold=True),
           fill=NAVY, anchor="la")
    d.text((rx + 70, 322), "97 injured", font=font(22, bold=True),
           fill=RED, anchor="la")

    # ---- 3. Four manga cards ----
    cards = [
        ("manga/ukraine.jpg", "UKRAINE", (211, 84, 0),
         "Russia: 1,246 drones downed",
         "Kyiv proposes a Black Sea ceasefire."),
        ("manga/taiwan.jpg", "TAIWAN", (30, 132, 73),
         "KMT holds Taipei as China circles",
         "China sends 33 warplanes, 8 warships."),
        ("manga/australia.jpg", "AUSTRALIA", (36, 113, 163),
         "Victoria swings right in landslide",
         "Conservatives end 12 years of Labor rule."),
        ("manga/gaza.jpg", "GAZA", (146, 43, 33),
         "Strike kills 2 MSF staff in Gaza",
         "Charity's Gaza toll reaches 17."),
    ]
    cw, gap = 236, 8
    for i, (path, tag, color, headline, body_text) in enumerate(cards):
        x = MARGIN + i * (cw + gap)
        img = cover_crop(Image.open(HERE / path), cw, 156, fx=0.5, fy=0.45)
        paste_rounded(page, img, (x, 360), 10, top_only=True)
        d.text((x, 524), tag, font=font(15, bold=True), fill=color, anchor="la")
        lines = fit(d, headline, font(21, bold=True), cw, 2,
                    f"{tag} headline")
        y = 545
        for line in lines:
            d.text((x, y), line, font=font(21, bold=True), fill=NAVY,
                   anchor="la")
            y += 26
        lines = fit(d, body_text, font(15), cw, 2, f"{tag} body")
        y = 600
        for line in lines:
            d.text((x, y), line, font=font(15), fill=NAVY, anchor="la")
            y += 19

    # ---- 4. Kamchatka strip ----
    d.rounded_rectangle([MARGIN, 653, W - MARGIN, 793], radius=12,
                        fill=(255, 255, 255))
    kimg = cover_crop(Image.open(MANGA / "kamchatka.jpg"),
                      300, 120, fx=0.5, fy=0.45)
    paste_rounded(page, kimg, (40, 663), 8)
    kx = 360
    d.text((kx, 665), "EARTHQUAKE", font=font(15, bold=True), fill=TEAL,
           anchor="la")
    d.text((kx, 686), "6.7", font=font(44, bold=True), fill=TEAL, anchor="la")
    d.text((kx + 92, 694), "6.7 quake hits Kamchatka",
           font=font(24, bold=True), fill=NAVY, anchor="la")
    kbody = fit(d, "A magnitude 6.7 earthquake strikes Russia's Kamchatka "
                   "Peninsula, with tremors recorded near Yelizovo.",
                font(16), W - MARGIN - kx, 2, "Kamchatka body")
    y = 736
    for line in kbody:
        d.text((kx, y), line, font=font(16), fill=NAVY, anchor="la")
        y += 21

    # ---- 5. ALSO TODAY: three manga panels + captions ----
    d.text((MARGIN, 805), "ALSO TODAY", font=font(20, bold=True), fill=NAVY,
           anchor="la")
    panels = split_also_today(MANGA / "also_today.jpg")
    today = [
        (panels[0], 0.30, "Saudi shoots down Houthi missile at Riyadh."),
        (panels[1], 0.45, "Germany passes record €556bn budget."),
        (panels[2], 0.50, "Myanmar airstrike kills about 20 at a wedding."),
    ]
    pw, pgap = 317, 8
    for i, (panel, fy, caption) in enumerate(today):
        x = MARGIN + i * (pw + pgap)
        img = cover_crop(panel, pw, 140, fx=0.5, fy=fy)
        paste_rounded(page, img, (x, 833), 6)
        cap = fit(d, caption, font(12), pw, 1, f"ALSO TODAY caption {i}")
        d.text((x, 981), cap[0], font=font(12), fill=NAVY, anchor="la")

    # ---- 6. Credit line ----
    d.text((MARGIN, 1004), "Illustrations: manga-style artwork drawn for "
           "this page", font=font(12), fill=GRAY, anchor="la")

    out = HERE / "entry.png"
    # The halftone manga art compresses poorly as full-colour PNG
    # (1.11 MB); a 256-colour adaptive palette keeps the look and
    # lands well under the 1 MiB cap.
    page_q = page.convert("P", palette=Image.ADAPTIVE, colors=256)
    page_q.save(out, optimize=True)
    data = out.read_bytes()
    if len(data) > 1_048_576:
        raise ValueError(f"entry.png too large: {len(data)} bytes > 1 MiB")
    print(f"entry.png: {len(data)} bytes, sha256 "
          f"{hashlib.sha256(data).hexdigest()}")
    return out


if __name__ == "__main__":
    build()
