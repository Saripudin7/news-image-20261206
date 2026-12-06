#!/usr/bin/env python3
"""Render entry.png for make.fun news-image-20261206.

Build-machine only (uses Pillow). The entry program main.py is stdlib-only
and just copies the pre-rendered entry.png to /output/entry.png.
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
BASE = os.path.dirname(os.path.abspath(__file__))

PAPER = (248, 244, 236)
INK = (25, 25, 35)
NAVY = (20, 33, 61)
NAVY2 = (27, 45, 82)
RED = (180, 35, 24)
GOLD = (201, 162, 39)
GREY = (90, 88, 82)
CARD = (255, 255, 255)
LINE = (205, 198, 184)
ORANGE = (214, 106, 20)
TEAL = (14, 116, 120)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_TITLE = font("DejaVuSerif-Bold.ttf", 50)
F_KICK = font("DejaVuSans-Bold.ttf", 26)
F_DATE = font("DejaVuSans.ttf", 26)
F_LEAD_H = font("DejaVuSans-Bold.ttf", 40)
F_LEAD_B = font("DejaVuSans.ttf", 22)
F_TAG = font("DejaVuSans-Bold.ttf", 20)
F_H = font("DejaVuSans-Bold.ttf", 25)
F_B = font("DejaVuSans.ttf", 20)
F_TICK_H = font("DejaVuSans-Bold.ttf", 22)
F_TICK = font("DejaVuSans.ttf", 20)
F_FOOT = font("DejaVuSans.ttf", 17)


def wrap(draw, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text_block(draw, x, y, lines, fnt, fill, leading):
    for ln in lines:
        draw.text((x, y), ln, font=fnt, fill=fill)
        y += leading
    return y


# ---------- icons (simple geometric drawings) ----------
def icon_scales(d, cx, cy, s, col):
    d.line([(cx, cy - s), (cx, cy + s)], fill=col, width=7)
    d.line([(cx - s, cy - s + 8), (cx + s, cy - s + 8)], fill=col, width=6)
    d.ellipse([cx - 7, cy - s - 4, cx + 7, cy - s + 10], fill=col)
    for sx in (-1, 1):
        ex = cx + sx * s
        d.line([(ex, cy - s + 8), (ex - 22, cy + s - 18)], fill=col, width=4)
        d.line([(ex, cy - s + 8), (ex + 22, cy + s - 18)], fill=col, width=4)
        d.polygon([(ex - 26, cy + s - 18), (ex + 26, cy + s - 18),
                   (ex, cy + s + 16)], fill=col)


def icon_flame(d, cx, cy, s, col):
    pts = [(cx, cy - s), (cx + s * 0.55, cy - s * 0.25),
           (cx + s * 0.75, cy + s * 0.25), (cx + s * 0.35, cy + s * 0.75),
           (cx, cy + s), (cx - s * 0.35, cy + s * 0.75),
           (cx - s * 0.75, cy + s * 0.25), (cx - s * 0.55, cy - s * 0.25)]
    d.polygon(pts, fill=col)
    d.ellipse([cx - s * 0.28, cy - s * 0.1, cx + s * 0.28, cy + s * 0.55],
              fill=GOLD)


def icon_burst(d, cx, cy, s, col):
    import math
    for k in range(12):
        a = math.pi * k / 6
        x2 = cx + int(math.cos(a) * s)
        y2 = cy + int(math.sin(a) * s)
        d.line([(cx, cy), (x2, y2)], fill=col, width=6)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=col)


def icon_house(d, cx, cy, s, col):
    d.polygon([(cx - s, cy - s * 0.2), (cx + s, cy - s * 0.2),
               (cx, cy - s)], fill=col)
    d.rectangle([cx - s, cy - s * 0.2, cx + s, cy + s * 0.7], fill=col)
    for i in (-2, -1, 0, 1, 2):
        x = cx + i * s * 0.36
        d.rectangle([x - 6, cy - s * 0.05, x + 6, cy + s * 0.55], fill=PAPER)
    d.rectangle([cx - s * 1.1, cy + s * 0.7, cx + s * 1.1, cy + s * 0.85],
                fill=col)


def icon_storm(d, cx, cy, s, col):
    d.ellipse([cx - s, cy - s * 0.55, cx - s * 0.1, cy + s * 0.25], fill=col)
    d.ellipse([cx - s * 0.55, cy - s * 0.8, cx + s * 0.45, cy + s * 0.25],
              fill=col)
    d.ellipse([cx + s * 0.1, cy - s * 0.55, cx + s, cy + s * 0.25], fill=col)
    d.polygon([(cx + s * 0.1, cy + s * 0.3), (cx - s * 0.15, cy + s * 0.95),
               (cx + s * 0.1, cy + s * 0.95), (cx - s * 0.05, cy + s * 1.35)],
              fill=GOLD)
    for dx in (-s * 0.6, -s * 0.25):
        d.line([(cx + dx, cy + s * 0.45), (cx + dx - 6, cy + s * 0.85)],
               fill=(90, 140, 200), width=5)


def icon_bus(d, cx, cy, s, col):
    d.rounded_rectangle([cx - s, cy - s * 0.55, cx + s, cy + s * 0.45],
                        radius=12, fill=col)
    for i in range(3):
        x0 = cx - s * 0.75 + i * s * 0.55
        d.rectangle([x0, cy - s * 0.35, x0 + s * 0.4, cy + s * 0.05],
                    fill=PAPER)
    d.ellipse([cx - s * 0.7, cy + s * 0.45, cx - s * 0.3, cy + s * 0.85],
              fill=INK)
    d.ellipse([cx + s * 0.3, cy + s * 0.45, cx + s * 0.7, cy + s * 0.85],
              fill=INK)
    d.line([(cx - s * 1.1, cy + s * 0.95), (cx + s * 1.1, cy + s * 0.95)],
           fill=GREY, width=5)


# ---------- build ----------
img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)

# header
d.rectangle([0, 0, W, 148], fill=NAVY)
d.rectangle([0, 148, W, 152], fill=GOLD)
d.text((36, 20), "THE WORLD IN ONE DAY", font=F_KICK, fill=GOLD)
d.text((36, 52), "SUNDAY, 6 DECEMBER 2026", font=F_TITLE, fill=(255, 255, 255))
d.text((36, 118), "Six stories from around the globe  •  make.fun",
       font=F_DATE, fill=(190, 198, 215))

# ---- lead story ----
LY, LH = 146, 206
d.rounded_rectangle([24, LY, W - 24, LY + LH], radius=10, fill=CARD,
                    outline=LINE, width=2)
d.rectangle([24, LY, 244, LY + LH], fill=NAVY2)
icon_scales(d, 134, LY + 108, 62, (255, 255, 255))
d.text((264, LY + 16), "UNITED STATES", font=F_TAG, fill=RED)
lead_head = wrap(d, "U.S. executes Fort Hood gunman by firing squad",
                 F_LEAD_H, W - 24 - 264 - 24)
draw_text_block(d, 264, LY + 44, lead_head, F_LEAD_H, INK, 46)
lead_body = wrap(
    d, "Nidal Hasan, who killed 13 in 2009, is put to death at Fort Hood, "
       "Texas — the U.S. military's first execution in 65 years.",
    F_LEAD_B, W - 24 - 264 - 24)
draw_text_block(d, 264, LY + 44 + len(lead_head) * 46 + 8, lead_body,
                F_LEAD_B, (60, 58, 54), 28)

# ---- 2x2 grid, stories 2-5 ----
grid = [
    ("CHINA", "Tunnel fire kills 26 in China",
     "A truck fire in an expressway tunnel in eastern China traps "
     "vehicles and kills 26 people.",
     icon_flame, ORANGE),
    ("UKRAINE • RUSSIA", "Ukraine hits chemical plant; Kyiv struck",
     "Ukraine hits a Tver plant said to make missile fuel; Russian "
     "strikes kill at least 10 in Kyiv.",
     icon_burst, RED),
    ("UNITED STATES", "Trump names Waltz press secretary",
     "President Trump picks UN envoy Mike Waltz as his new White House "
     "press secretary.",
     icon_house, NAVY2),
    ("GAZA", "Gaza braces for another storm",
     "Storms hit 220,000 people and damaged 103,000 tents; Gaza braces "
     "for more rain.",
     icon_storm, TEAL),
]
GY, GH, GAP = 366, 180, 14
CW = (W - 48 - GAP) // 2
for i, (tag, head, body, icon, col) in enumerate(grid):
    gx = 24 + (i % 2) * (CW + GAP)
    gy = GY + (i // 2) * (GH + GAP)
    d.rounded_rectangle([gx, gy, gx + CW, gy + GH], radius=10, fill=CARD,
                        outline=LINE, width=2)
    icon(d, gx + 62, gy + 62, 40, col)
    tx = gx + 122
    d.text((tx, gy + 14), tag, font=F_TAG, fill=RED)
    hl = wrap(d, head, F_H, CW - 122 - 16)
    draw_text_block(d, tx, gy + 40, hl, F_H, INK, 29)
    bl = wrap(d, body, F_B, CW - 122 - 16)
    draw_text_block(d, tx, gy + 40 + len(hl) * 29 + 4, bl, F_B,
                    (60, 58, 54), 24)

# ---- story 6 band ----
SY, SH = 752, 108
d.rounded_rectangle([24, SY, W - 24, SY + SH], radius=10, fill=CARD,
                    outline=LINE, width=2)
icon_bus(d, 92, SY + 42, 52, RED)
d.text((168, SY + 8), "MYANMAR", font=F_TAG, fill=RED)
d.text((168, SY + 32), "School bus crash kills 24 in Myanmar",
       font=F_H, fill=INK)
s6 = wrap(d, "A bus carrying students and teachers plunges into a ravine "
             "on the road to Mandalay.", F_B, W - 24 - 168 - 24)
draw_text_block(d, 168, SY + 62, s6, F_B, (60, 58, 54), 24)

# ---- ticker ----
TY = 868
d.rectangle([0, TY, W, H], fill=NAVY)
d.rectangle([0, TY, W, TY + 4], fill=GOLD)
d.text((36, TY + 10), "ALSO TODAY", font=F_TICK_H, fill=GOLD)
ticker = [
    "Gambia votes as President Barrow seeks a third term",
    "UK spy chief: over 600,000 Russian troops killed in Ukraine",
    "South-east Australia on bushfire alert in a heatwave",
    "EU, UK and NATO press Putin to set a date for peace talks",
]
ty = TY + 42
for item in ticker:
    d.text((36, ty), "•  " + item, font=F_TICK, fill=(235, 236, 240))
    ty += 25

out = os.path.join(BASE, "entry.png")
img.save(out, "PNG", optimize=True)
print("wrote", out, os.path.getsize(out), "bytes")
