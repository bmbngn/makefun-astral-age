#!/usr/bin/env python3
"""ASTRAL AGE - Episode I: The Star Pilgrim.

An original 48-second vertical pilot for an 80s New Age space-magic
fantasy series, rendered entirely in code: every sky, planet, crystal
and the hooded Star Pilgrim are drawn procedurally with Pillow, and the
synth-pad / bell soundtrack is synthesised sample by sample.  Nothing
is borrowed - no footage, art, music, logos or existing characters.

Run:  python3 make_video.py            -> writes video.mp4 beside this file
Then make keyframes.jpg with the exact ffmpeg commands in README.md.
Requires: Pillow, numpy, ffmpeg on PATH.
"""
import math
import os
import random
import subprocess
import sys
import wave
from array import array

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 24
CHAPTER = 6.0            # eight chapters of six seconds = 48 s
CHAPTERS = 8
DURATION = CHAPTER * CHAPTERS
HERE = os.path.dirname(os.path.abspath(__file__))

FONT_DIRS = ["/usr/share/fonts/truetype/dejavu",
             "/usr/share/fonts/truetype/liberation",
             "/Library/Fonts", "C:/Windows/Fonts"]


def font(name, size):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


SERIF = lambda s: font("DejaVuSerif-Bold.ttf", s)     # noqa: E731
SANS = lambda s: font("DejaVuSans.ttf", s)            # noqa: E731
SANSB = lambda s: font("DejaVuSans-Bold.ttf", s)      # noqa: E731

# ---------------------------------------------------------------- palettes
# (top, horizon, nebula accents) per chapter - indigo / magenta / teal / gold
SKIES = [
    ((10, 6, 38), (86, 30, 96), [(255, 110, 180), (120, 70, 220)]),
    ((4, 18, 44), (10, 84, 96), [(40, 220, 200), (70, 120, 255)]),
    ((16, 4, 44), (96, 24, 110), [(255, 80, 200), (150, 80, 255)]),
    ((6, 8, 34), (40, 40, 110), [(255, 200, 120), (110, 140, 255)]),
    ((2, 22, 40), (8, 70, 92), [(80, 255, 220), (255, 150, 200)]),
    ((12, 2, 40), (70, 16, 96), [(255, 170, 80), (255, 90, 160)]),
    ((4, 26, 34), (16, 96, 84), [(120, 255, 190), (255, 220, 140)]),
    ((18, 8, 44), (150, 64, 84), [(255, 190, 110), (255, 120, 170)]),
]

CAPTIONS = [
    "WHEN THE STARS FORGOT HER NAME,",
    "SHE CROSSED THE BRIDGE OF SLEEPING LIGHT",
    "AND ASKED THE CRYSTALS FOR THE WAY HOME.",
    "THE SKY ANSWERED WITH A SINGLE STAR.",
    "A RIVER OF LIGHT CARRIED HER ONWARD,",
    "THROUGH THE DOOR THE GALAXY KEEPS OPEN,",
    "PAST THE TWIN MOONS, UNDER FALLING FIRE,",
    "UNTIL DAWN REMEMBERED HER AT LAST.",
]


def gradient(top, bottom):
    t = np.linspace(0.0, 1.0, H)[:, None, None]
    a = np.array(top, dtype=np.float32)[None, None, :]
    b = np.array(bottom, dtype=np.float32)[None, None, :]
    img = (a * (1 - t) + b * t).astype(np.uint8)
    return Image.fromarray(np.repeat(img, W, axis=1), "RGB")


def nebula(img, accents, seed, strength=90):
    rng = random.Random(seed)
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(26):
        cx, cy = rng.uniform(0, W), rng.uniform(0, H * 0.78)
        r = rng.uniform(70, 260)
        col = accents[i % len(accents)]
        d.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.55],
                  fill=tuple(int(c * rng.uniform(0.25, 0.6)) for c in col))
    layer = layer.filter(ImageFilter.GaussianBlur(60))
    return Image.fromarray(
        np.clip(np.asarray(img, dtype=np.int16)
                + np.asarray(layer, dtype=np.int16) * strength // 100,
                0, 255).astype(np.uint8), "RGB")


def starfield(seed, n=420):
    rng = random.Random(seed)
    return [(rng.uniform(0, W), rng.uniform(0, H * 0.92),
             rng.uniform(0.6, 2.6), rng.uniform(0, 6.28),
             rng.choice([(255, 255, 255), (200, 225, 255),
                         (255, 235, 200), (255, 205, 235)]))
            for _ in range(n)]


STARS = [starfield(1000 + i) for i in range(CHAPTERS)]


def draw_stars(d, stars, t):
    for x, y, r, ph, col in stars:
        tw = 0.55 + 0.45 * math.sin(t * 2.2 + ph)
        c = tuple(int(v * tw) for v in col)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        if r > 2.1:  # four-point sparkle on the brightest
            s = r * 4.2 * tw
            d.line([x - s, y, x + s, y], fill=c, width=1)
            d.line([x, y - s, x, y + s], fill=c, width=1)


def glow(d, cx, cy, r, col, layers=7):
    for i in range(layers, 0, -1):
        rr = r * i / layers
        f = (1 - i / (layers + 1)) ** 2
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  fill=tuple(min(255, c * 2) for c in col)
                  + (int(52 * f) + 6,))


def ridge(d, base_y, amp, seed, col, phase=0.0):
    rng = random.Random(seed)
    pts = []
    peaks = [rng.uniform(0.2, 1.0) for _ in range(9)]
    for x in range(-40, W + 41, 20):
        k = (x + 40) / (W + 80) * 8
        i = min(int(k), 7)
        f = k - i
        y = base_y - amp * (peaks[i] * (1 - f) + peaks[i + 1] * f)
        pts.append((x, y + 6 * math.sin(phase + x * 0.01)))
    d.polygon(pts + [(W + 40, H), (-40, H)], fill=col)
    d.line(pts, fill=tuple(min(255, c + 70) for c in col), width=2)
    return pts


def pilgrim(d, cx, ground_y, h, t, flip=1, orb=(255, 214, 130)):
    """The Star Pilgrim: hooded cloak, star-gem, flowing scarf, staff."""
    bob = 3 * math.sin(t * 1.6)
    top = ground_y - h + bob
    cloak = (16, 12, 40)
    rim = (255, 170, 210)
    sway = 10 * math.sin(t * 1.1)
    # scarf streaming behind
    scarf = [(cx, top + h * 0.20)]
    for i in range(1, 7):
        scarf.append((cx - flip * i * h * 0.075,
                      top + h * 0.20 + i * h * 0.028
                      + 9 * math.sin(t * 3.0 - i * 0.9)))
    for i in range(6, 0, -1):
        scarf.append((cx - flip * i * h * 0.075,
                      top + h * 0.27 + i * h * 0.028
                      + 9 * math.sin(t * 3.0 - i * 0.9)))
    d.polygon(scarf, fill=(150, 40, 110))
    # cloak body, flaring to the hem
    body = [(cx - h * 0.055, top + h * 0.16), (cx + h * 0.055, top + h * 0.16),
            (cx + h * 0.20 + sway * 0.4, ground_y),
            (cx + h * 0.07, ground_y - h * 0.03),
            (cx, ground_y), (cx - h * 0.09, ground_y - h * 0.025),
            (cx - h * 0.21 + sway * 0.4, ground_y)]
    d.polygon(body, fill=cloak)
    d.line(body[1:4], fill=rim, width=max(2, int(h * 0.012)))
    # star-speckled cloak hem
    rng = random.Random(7)
    for _ in range(26):
        sx = cx + rng.uniform(-0.16, 0.16) * h
        sy = ground_y - rng.uniform(0.02, 0.42) * h
        d.ellipse([sx - 1.6, sy - 1.6, sx + 1.6, sy + 1.6],
                  fill=(255, 230, 180))
    # hood and shadowed face with one star-gem
    hr = h * 0.13
    d.ellipse([cx - hr, top, cx + hr, top + hr * 2.15], fill=cloak)
    d.arc([cx - hr, top, cx + hr, top + hr * 2.15], 300, 130,
          fill=rim, width=max(2, int(h * 0.014)))
    fr = hr * 0.62
    d.ellipse([cx - fr, top + hr * 0.45, cx + fr, top + hr * 0.45 + fr * 2],
              fill=(8, 6, 24))
    gy = top + hr * 1.02
    glow(d, cx, gy, hr * 0.55, (120, 90, 40), layers=5)
    d.polygon([(cx, gy - hr * 0.30), (cx + hr * 0.11, gy - hr * 0.08),
               (cx + hr * 0.30, gy), (cx + hr * 0.11, gy + hr * 0.08),
               (cx, gy + hr * 0.30), (cx - hr * 0.11, gy + hr * 0.08),
               (cx - hr * 0.30, gy), (cx - hr * 0.11, gy - hr * 0.08)],
              fill=(255, 226, 150))
    # staff with a captive star
    sx = cx + flip * h * 0.24
    d.line([sx, ground_y, sx + flip * h * 0.03, top + h * 0.06],
           fill=(60, 40, 90), width=max(3, int(h * 0.016)))
    ox, oy = sx + flip * h * 0.03, top + h * 0.045
    glow(d, ox, oy, h * 0.10, tuple(c // 2 for c in orb), layers=6)
    d.ellipse([ox - h * 0.028, oy - h * 0.028, ox + h * 0.028, oy + h * 0.028],
              fill=orb)


def planet(d, cx, cy, r, t, base=(190, 110, 200), ring=(255, 205, 160)):
    glow(d, cx, cy, r * 1.5, (70, 40, 90), layers=6)
    # far half of the ring
    for i, rr in enumerate((1.85, 1.62, 1.42)):
        d.arc([cx - r * rr, cy - r * rr * 0.30, cx + r * rr, cy + r * rr * 0.30],
              180, 360, fill=tuple(int(c * (0.55 + 0.18 * i)) for c in ring),
              width=max(2, int(r * 0.045)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=base)
    # banded atmosphere, clipped to the disc
    for i in range(7):
        yy = cy - r + (i + 0.5) * 2 * r / 7
        half = math.sqrt(max(0.0, r * r - (yy - cy) ** 2))
        shade = 0.72 + 0.10 * math.sin(i * 1.7 + t * 0.15)
        d.line([cx - half, yy, cx + half, yy],
               fill=tuple(min(255, int(c * shade + 26)) for c in base),
               width=max(2, int(r * 0.10)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 220, 240), width=2)
    for i, rr in enumerate((1.85, 1.62, 1.42)):  # near half of the ring
        d.arc([cx - r * rr, cy - r * rr * 0.30, cx + r * rr, cy + r * rr * 0.30],
              0, 180, fill=tuple(int(c * (0.75 + 0.12 * i)) for c in ring),
              width=max(2, int(r * 0.045)))


def meteor(d, x, y, length, ang=0.6, col=(255, 240, 210)):
    dx, dy = math.cos(ang), math.sin(ang)
    for i in range(12):
        f = i / 12
        px, py = x - dx * length * f, y - dy * length * f
        c = tuple(int(v * (1 - f) ** 1.6) for v in col)
        r = 3.2 * (1 - f) + 0.5
        d.ellipse([px - r, py - r, px + r, py + r], fill=c)


def caption(d, text, alpha=1.0):
    f = SANSB(25)
    # wrap to at most two centred lines
    words, lines, cur = text.split(), [], ""
    for w in words:
        if d.textlength(cur + " " + w, font=f) > W - 110 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    y = H - 118 - 34 * (len(lines) - 1)
    for line in lines:
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2 + 2, y + 2), line, font=f, fill=(0, 0, 0))
        d.text(((W - tw) / 2, y), line, font=f,
               fill=tuple(int(c * alpha) for c in (255, 240, 220)))
        y += 34


def title(d, big, small, cy, scale=1.0):
    f = SERIF(int(76 * scale))
    tw = d.textlength(big, font=f)
    for off, col in ((4, (40, 10, 70)), (2, (200, 80, 180)), (0, (255, 236, 200))):
        d.text(((W - tw) / 2 + off, cy + off), big, font=f, fill=col)
    f2 = SANSB(int(27 * scale))
    tw2 = d.textlength(small, font=f2)
    d.text(((W - tw2) / 2, cy + int(96 * scale)), small, font=f2,
           fill=(190, 230, 255))
    y = cy + int(84 * scale)
    d.line([W / 2 - 190 * scale, y, W / 2 - 24 * scale, y],
           fill=(255, 200, 130), width=2)
    d.line([W / 2 + 24 * scale, y, W / 2 + 190 * scale, y],
           fill=(255, 200, 130), width=2)
    d.polygon([(W / 2, y - 9 * scale), (W / 2 + 4 * scale, y - 2 * scale),
               (W / 2 + 12 * scale, y), (W / 2 + 4 * scale, y + 2 * scale),
               (W / 2, y + 9 * scale), (W / 2 - 4 * scale, y + 2 * scale),
               (W / 2 - 12 * scale, y), (W / 2 - 4 * scale, y - 2 * scale)],
              fill=(255, 226, 150))


# ------------------------------------------------------------------ scenes
def scene(ch, p, t):
    top, horizon, accents = SKIES[ch]
    img = nebula(gradient(top, horizon), accents, 500 + ch)
    d = ImageDraw.Draw(img, "RGBA")
    draw_stars(d, STARS[ch], t)
    zoom = 1.0 + 0.05 * p                      # slow push-in every chapter

    if ch == 0:      # opening: ringed planet over the ridge, title
        planet(d, W * 0.5, 330 - 26 * p, 168, t)
        meteor(d, 120 + 480 * ((t * 0.14) % 1), 150 + 190 * ((t * 0.14) % 1), 130)
        ridge(d, 1010, 150, 11, (24, 14, 58))
        ridge(d, 1120, 110, 12, (12, 8, 34))
        pilgrim(d, W * 0.5, 1135, 300, t)
        title(d, "ASTRAL AGE", "EPISODE I · THE STAR PILGRIM", 640)
    elif ch == 1:    # bridge of sleeping light between floating isles
        planet(d, W * 0.82, 210, 74, t, base=(90, 190, 200))
        for i, (ix, iy, iw) in enumerate([(90, 470, 150), (330, 400, 190),
                                          (590, 480, 150), (200, 760, 170),
                                          (520, 820, 200)]):
            bob = 8 * math.sin(t * 0.8 + i * 1.7)
            d.polygon([(ix - iw / 2, iy + bob), (ix + iw / 2, iy + bob),
                       (ix + iw * 0.18, iy + 90 + bob), (ix, iy + 130 + bob),
                       (ix - iw * 0.22, iy + 84 + bob)], fill=(18, 34, 66))
            d.line([ix - iw / 2, iy + bob, ix + iw / 2, iy + bob],
                   fill=(120, 255, 225), width=3)
        for i in range(15):                     # stepping stones of light
            f = i / 14
            x = 70 + f * (W - 140)
            y = 640 - 150 * math.sin(f * math.pi) + 6 * math.sin(t * 2 + i)
            glow(d, x, y, 26, (30, 90, 90), layers=4)
            d.ellipse([x - 13, y - 5, x + 13, y + 5], fill=(170, 255, 240))
        px = 90 + (W - 180) * p
        py = 640 - 150 * math.sin(p * math.pi)
        pilgrim(d, px, py - 4, 215, t)
        ridge(d, 1180, 90, 21, (8, 20, 44))
    elif ch == 2:    # crystal monoliths
        glow(d, W / 2, 430, 300, (80, 30, 90), layers=7)
        for i, (mx, mh, mw) in enumerate([(80, 560, 74), (190, 760, 92),
                                          (360, 880, 116), (530, 720, 92),
                                          (650, 520, 70)]):
            sway = 3 * math.sin(t * 0.7 + i)
            base_y = 1090
            d.polygon([(mx - mw / 2, base_y), (mx + sway, base_y - mh),
                       (mx + mw / 2, base_y)], fill=(44, 20, 86))
            d.polygon([(mx, base_y), (mx + sway, base_y - mh),
                       (mx + mw / 2, base_y)], fill=(96, 44, 150))
            d.line([mx + sway, base_y - mh, mx, base_y],
                   fill=(255, 170, 240), width=3)
            glow(d, mx + sway, base_y - mh, 44, (90, 40, 90), layers=4)
        for i in range(5):                      # beams between crystal tips
            a = (i * 1.35 + t * 0.5) % 6.28
            x = W / 2 + 250 * math.cos(a)
            y = 300 + 120 * math.sin(a)
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 220, 250))
        ridge(d, 1130, 70, 31, (14, 8, 40))
        pilgrim(d, W * 0.5, 1150, 240, t, orb=(255, 170, 240))
    elif ch == 3:    # close portrait: the sky answers with one star
        glow(d, W / 2, 330, 240, (70, 60, 110), layers=7)
        for rr in (150, 205, 262):              # chrome halo rings
            d.ellipse([W / 2 - rr, 430 - rr, W / 2 + rr, 430 + rr],
                      outline=(255, 205, 150), width=3)
        for i in range(12):                     # orbiting sigil stars
            a = t * 0.35 + i * math.pi / 6
            x, y = W / 2 + 262 * math.cos(a), 430 + 262 * math.sin(a)
            d.polygon([(x, y - 11), (x + 3, y - 3), (x + 11, y), (x + 3, y + 3),
                       (x, y + 11), (x - 3, y + 3), (x - 11, y),
                       (x - 3, y - 3)], fill=(255, 226, 150))
        pilgrim(d, W / 2, 1245, 760, t)
        meteor(d, 90 + 520 * ((t * 0.11 + 0.4) % 1),
               120 + 200 * ((t * 0.11 + 0.4) % 1), 150)
    elif ch == 4:    # river of light, manta of light
        for band in range(6):                   # flowing aurora river
            pts = []
            for x in range(0, W + 1, 24):
                y = 300 + band * 95 + 70 * math.sin(x * 0.008 + t * 0.9 + band)
                pts.append((x, y))
            col = [(60, 255, 210), (90, 200, 255), (255, 150, 220)][band % 3]
            d.line(pts, fill=tuple(c // 3 for c in col), width=26)
            d.line(pts, fill=col, width=3)
        mx = -140 + (W + 280) * p              # the light-manta crosses
        my = 520 + 60 * math.sin(t * 0.9)
        flap = 46 * math.sin(t * 2.4)
        wing = []
        for i in range(21):                     # crescent wings, flapping
            f = i / 20
            wing.append((mx - 230 + 460 * f,
                         my - 58 * math.sin(f * math.pi)
                         + flap * (2 * f - 1) ** 2))
        for i in range(20, -1, -1):
            f = i / 20
            wing.append((mx - 230 + 460 * f,
                         my + 34 - 30 * math.sin(f * math.pi)
                         + flap * (2 * f - 1) ** 2))
        d.polygon(wing, fill=(190, 242, 255))
        d.ellipse([mx - 78, my - 40, mx + 96, my + 42], fill=(225, 252, 255))
        d.ellipse([mx + 52, my - 12, mx + 66, my + 2], fill=(10, 40, 70))
        for i in range(9):                      # star spots along the wings
            f = i / 8
            sx = mx - 200 + 400 * f
            sy = my - 34 * math.sin(f * math.pi) + flap * (2 * f - 1) ** 2
            d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(255, 240, 200))
        d.line([mx - 60, my + 40, mx - 170, my + 130 + flap],
                fill=(210, 250, 255), width=5)
        glow(d, mx + 40, my, 90, (60, 90, 90), layers=5)
        ridge(d, 1080, 130, 41, (10, 26, 52))
        pilgrim(d, W * 0.38, 1130, 255, t, orb=(150, 255, 230))
    elif ch == 5:    # galaxy door: spiral portal, ascending steps
        cx, cy = W / 2, 470
        glow(d, cx, cy, 330, (90, 45, 60), layers=7)
        for arm in range(3):
            for i in range(90):
                f = i / 90
                a = arm * 2.09 + f * 4.6 + t * 0.22
                r = 26 + f * 300
                x, y = cx + r * math.cos(a), cy + r * math.sin(a) * 0.92
                s = 1.5 + 5.5 * (1 - f)
                col = [(255, 220, 170), (255, 150, 200), (170, 200, 255)][arm]
                d.ellipse([x - s, y - s, x + s, y + s],
                          fill=tuple(int(c * (1 - f * 0.55)) for c in col))
        glow(d, cx, cy, 70, (140, 100, 60), layers=6)
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 244, 214))
        for i in range(7):                      # steps of light rising
            x = 120 + i * 72
            y = 1120 - i * 62
            glow(d, x, y, 34, (70, 50, 30), layers=4)
            d.rounded_rectangle([x - 34, y - 7, x + 34, y + 7], 7,
                                fill=(255, 226, 170))
        pilgrim(d, 120 + 6 * 72 * min(1.0, p * 1.15),
                1112 - 6 * 62 * min(1.0, p * 1.15), 205, t)
        ridge(d, 1200, 70, 51, (16, 8, 38))
    elif ch == 6:    # twin moons, chrome pyramid, falling fire
        for (mx, my, mr, col) in [(165, 265, 92, (235, 240, 255)),
                                  (545, 190, 58, (255, 226, 200))]:
            glow(d, mx, my, mr * 1.7, (45, 55, 55), layers=6)
            d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=col)
            rng = random.Random(int(mx))
            for _ in range(9):
                ox, oy = rng.uniform(-0.6, 0.6) * mr, rng.uniform(-0.6, 0.6) * mr
                cr = rng.uniform(0.08, 0.22) * mr
                d.ellipse([mx + ox - cr, my + oy - cr, mx + ox + cr, my + oy + cr],
                          fill=tuple(int(c * 0.82) for c in col))
        for i in range(7):                      # meteor shower
            f = (t * 0.16 + i * 0.17) % 1
            meteor(d, 60 + i * 105 + 260 * f, 90 + 420 * f, 120)
        apex, base_y = (W / 2, 560), 1110       # chrome pyramid
        d.polygon([(70, base_y), apex, (W / 2, base_y)], fill=(120, 140, 190))
        d.polygon([apex, (W - 70, base_y), (W / 2, base_y)], fill=(52, 66, 110))
        for i in range(1, 6):
            y = apex[1] + (base_y - apex[1]) * i / 6
            half = (W / 2 - 70) * i / 6
            d.line([W / 2 - half, y, W / 2 + half, y],
                   fill=(190, 240, 220), width=2)
        glow(d, apex[0], apex[1], 80, (70, 90, 70), layers=5)
        ridge(d, 1150, 80, 61, (8, 30, 34))
        pilgrim(d, W * 0.5, 1175, 250, t, orb=(170, 255, 205))
    else:            # dawn return - the opening composition, golden
        glow(d, W / 2, 760, 380, (120, 60, 40), layers=7)
        for i in range(24):                     # sun rays
            a = i * math.pi / 12 + t * 0.03
            d.line([W / 2 + 130 * math.cos(a), 760 + 130 * math.sin(a),
                    W / 2 + 330 * math.cos(a), 760 + 330 * math.sin(a)],
                   fill=(255, 190, 120), width=3)
        d.ellipse([W / 2 - 118, 760 - 118, W / 2 + 118, 760 + 118],
                  fill=(255, 214, 150))
        planet(d, W * 0.5, 352 - 18 * p, 104, t, base=(220, 140, 170))
        ridge(d, 1010, 150, 11, (44, 22, 62))
        ridge(d, 1120, 110, 12, (24, 14, 44))
        pilgrim(d, W * 0.5, 1135, 300, t)
        title(d, "ASTRAL AGE", "THE PILGRIM RETURNS · EPISODE II SOON", 84,
              scale=0.82)

    caption(d, CAPTIONS[ch])
    if zoom > 1.001:                            # gentle push-in
        nw, nh = int(W * zoom), int(H * zoom)
        img = img.resize((nw, nh), Image.BILINEAR).crop(
            ((nw - W) // 2, (nh - H) // 2, (nw - W) // 2 + W,
             (nh - H) // 2 + H))
    # vignette
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse([-W * 0.35, -H * 0.22, W * 1.35, H * 1.22],
                                fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(90))
    black = Image.new("RGB", (W, H), (2, 2, 10))
    return Image.composite(img, black, vig)


def frame(t):
    ch = min(int(t // CHAPTER), CHAPTERS - 1)
    p = (t - ch * CHAPTER) / CHAPTER
    img = scene(ch, p, t)
    if p > 0.90 and ch < CHAPTERS - 1:          # 0.6 s crossfade
        nxt = scene(ch + 1, (p - 0.90) / 0.10 * 0.10, t)
        img = Image.blend(img, nxt, (p - 0.90) / 0.10)
    fade = min(1.0, t / 0.8, (DURATION - t) / 1.0)
    if fade < 1.0:
        img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img,
                          max(0.0, fade))
    return img


# ------------------------------------------------------------------- audio
def synth_wav(path):
    """Original New Age pad: slow chords, pentatonic bells, low drone."""
    sr = 22050
    n = int(sr * DURATION)
    chords = [[110.0, 164.81, 261.63, 329.63],      # Am
              [87.31, 174.61, 261.63, 349.23],      # F
              [98.0, 196.0, 293.66, 392.0],         # G
              [130.81, 196.0, 261.63, 329.63]]      # C
    bells = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    rng = random.Random(42)
    bell_at = [(i * 0.75 + rng.uniform(-0.05, 0.05), rng.choice(bells))
               for i in range(int(DURATION / 0.75))]
    t = np.arange(n) / sr
    env = np.minimum(1.0, np.minimum(t / 2.0, (DURATION - t) / 2.5))
    s = 0.10 * np.sin(2 * np.pi * 55.0 * t)                   # drone
    for ci, ch in enumerate(chords * 2):                      # 12 s pads
        seg = (t >= ci * 12) & (t < (ci + 1) * 12)
        fade = np.minimum(1.0, np.minimum((t - ci * 12) / 2.0,
                                          ((ci + 1) * 12 - t) / 2.0))
        for f in ch:
            swell = 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t + f)
            s += np.where(seg, fade, 0.0) * 0.055 * swell * (
                np.sin(2 * np.pi * f * t)
                + 0.4 * np.sin(2 * np.pi * f * 2 * t))
    for bt, bf in bell_at:                                    # bells
        i0, i1 = int(bt * sr), min(n, int((bt + 2.2) * sr))
        dt = t[i0:i1] - bt
        s[i0:i1] += 0.10 * np.exp(-2.4 * dt) * np.sin(2 * np.pi * bf * dt)
    out = array("h", (np.clip(s * env, -1.0, 1.0) * 30000).astype("<i2")
                .tobytes())
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(out.tobytes())


def main():
    out_mp4 = os.path.join(HERE, "video.mp4")
    wav = os.path.join(HERE, ".soundtrack.wav")
    print("synthesising soundtrack ...", flush=True)
    synth_wav(wav)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
           "-shortest", "-movflags", "+faststart", out_mp4]
    print("rendering", int(DURATION * FPS), "frames ...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DURATION * FPS)
    for i in range(total):
        proc.stdin.write(frame(i / FPS).tobytes())
        if i % (FPS * 6) == 0:
            print(f"  chapter {i // (FPS * 6) + 1}/8", flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    if proc.returncode != 0:
        sys.exit(f"ffmpeg failed ({proc.returncode})")
    print("wrote", out_mp4, os.path.getsize(out_mp4), "bytes")


if __name__ == "__main__":
    main()
