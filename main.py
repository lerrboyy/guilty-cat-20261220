#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

Draws one 1024x1024 PNG using ONLY the Python standard library (the
grader image is stock python:3.13 -- no Pillow, no font files): a
dramatically guilty orange tabby sitting bolt upright at a kitchen
table at 3:07 AM, holding a sign that reads "THE MUG JUMPED.", while a
freshly knocked-over mug pours coffee across the table, paw prints lead
from the puddle to the cat, and a splashed laptop shows an unsaved
thesis. Caption: "HE HAS REQUESTED A LAWYER."

Rendering: a tiny scanline rasterizer at 2x supersample, box-downsampled
for anti-aliasing; lettering is an embedded vector stroke font; the PNG
is encoded with zlib/struct. Deterministic: all grain/splash randomness
is seeded. Writes entry.png into $MAKEFUN_OUTPUT_DIR (the grader sets
it to /output), else /output if it exists, else ./output.
"""

import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor; design space is 1024x1024
W = H = 1024 * S
rng = random.Random(20261220)
buf = bytearray(W * H * 3)

# palette
INK = (43, 32, 28)
WALL = (31, 64, 66)
WALL_D = (24, 50, 52)
CONE = (74, 96, 84)        # lamp light cone over the wall
CONE_IN = (96, 118, 96)
TABLE = (150, 98, 58)
TABLE_D = (122, 76, 42)
CAT = (238, 145, 52)
CAT_D = (205, 108, 32)
CAT_L = (250, 183, 102)
CREAM = (255, 238, 214)
PINK = (244, 130, 140)
COFFEE = (74, 42, 22)
COFFEE_L = (112, 68, 34)
MUG = (214, 48, 49)
MUG_D = (168, 32, 36)
PAPER = (255, 250, 235)
YELLOW = (255, 214, 84)
BLUE = (140, 205, 235)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- raster
def _span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W, x1)
    if x1 <= x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def fill_poly(pts, color):
    """Scanline even-odd polygon fill. pts are design-space (x, y)."""
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(H - 1, int(math.ceil(max(ys))))
    n = len(p)
    for y in range(y0, y1 + 1):
        cy = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = p[i]
            bx, by = p[(i + 1) % n]
            if (ay <= cy < by) or (by <= cy < ay):
                xs.append(ax + (cy - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(math.ceil(xs[i] - 0.5)),
                  int(math.ceil(xs[i + 1] - 0.5)), color)


def _circle_pts(cx, cy, r, n=14):
    return [(cx + r * math.cos(2 * math.pi * i / n),
             cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def thick_line(pts, color, width, closed=False):
    """Polyline with round joints/caps, drawn as capsules + joint discs."""
    r = width / 2.0
    seq = list(pts) + ([pts[0]] if closed else [])
    for (ax, ay), (bx, by) in zip(seq, seq[1:]):
        dx, dy = bx - ax, by - ay
        ln = math.hypot(dx, dy)
        if ln < 1e-9:
            continue
        nx, ny = -dy / ln * r, dx / ln * r
        fill_poly([(ax + nx, ay + ny), (bx + nx, by + ny),
                    (bx - nx, by - ny), (ax - nx, ay - ny)], color)
    for cx, cy in seq:
        fill_poly(_circle_pts(cx, cy, r), color)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=56):
    ca, sa = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return out


def ell(b, fill, outline=INK, width=5):
    cx, cy = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
    rx, ry = (b[2] - b[0]) / 2.0, (b[3] - b[1]) / 2.0
    pts = ellipse_pts(cx, cy, rx, ry)
    if fill is not None:
        fill_poly(pts, fill)
    if outline is not None:
        thick_line(pts, outline, width, closed=True)


def rect(b, fill, outline=None, width=5):
    pts = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]
    if fill is not None:
        fill_poly(pts, fill)
    if outline is not None:
        thick_line(pts, outline, width, closed=True)


def rrect_pts(b, r, rot=0.0, cx=None, cy=None):
    x0, y0, x1, y1 = b
    pts = []
    for ccx, ccy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                         (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for i in range(7):
            t = math.radians(a0 + 90 * i / 6.0)
            pts.append((ccx + r * math.cos(t), ccy + r * math.sin(t)))
    if rot:
        cx = (x0 + x1) / 2.0 if cx is None else cx
        cy = (y0 + y1) / 2.0 if cy is None else cy
        ca, sa = math.cos(rot), math.sin(rot)
        pts = [(cx + (x - cx) * ca - (y - cy) * sa,
                cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]
    return pts


def rrect(b, r, fill, outline=INK, width=5, rot=0.0):
    pts = rrect_pts(b, r, rot)
    if fill is not None:
        fill_poly(pts, fill)
    if outline is not None:
        thick_line(pts, outline, width, closed=True)


def line(pts, fill=INK, width=5):
    thick_line(pts, fill, width)


def poly(pts, fill, outline=INK, width=5):
    if fill is not None:
        fill_poly(pts, fill)
    if outline is not None:
        thick_line(pts, outline, width, closed=True)


def arc(b, a0, a1, fill=INK, width=5):
    cx, cy = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
    rx, ry = (b[2] - b[0]) / 2.0, (b[3] - b[1]) / 2.0
    steps = max(8, int(abs(a1 - a0) / 4))
    pts = []
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    thick_line(pts, fill, width)


def droplet(cx, cy, r, fill=BLUE):
    poly([(cx, cy - r * 1.5), (cx - r, cy + r * 0.4),
          (cx + r, cy + r * 0.4)], fill, outline=None)
    ell((cx - r, cy - r * 0.2, cx + r, cy + r * 1.1), fill, outline=None)


def paw_print(cx, cy, r, angle_deg, fill=COFFEE):
    """One coffee paw print: main pad plus four toe beans, rotated."""
    rot = math.radians(angle_deg)
    ca, sa = math.cos(rot), math.sin(rot)

    def place(dx, dy, rx, ry):
        px = cx + (dx * ca - dy * sa) * r
        py = cy + (dx * sa + dy * ca) * r
        fill_poly(ellipse_pts(px, py, rx * r, ry * r, rot, n=28), fill)

    place(0, 0.4, 1.0, 0.65)
    for dx, dy, tr in [(-1.05, -0.55, 0.42), (-0.38, -0.95, 0.46),
                       (0.38, -0.95, 0.46), (1.05, -0.55, 0.42)]:
        place(dx, dy, tr, tr)


def steam(cx, cy, scale=1.0):
    for dx in (-26, 0, 26):
        pts = []
        for i in range(21):
            t = i / 20.0
            pts.append((cx + dx * scale + math.sin(t * 5.2 + dx) * 9 * scale,
                        cy - t * 74 * scale))
        line(pts, fill=(235, 245, 245), width=max(3, int(5 * scale)))


# ------------------------------------------------- embedded stroke font
# Glyphs on an 8x12 grid (x 0..8, y 0 top .. 12 baseline), polylines.
_O = [(4, 0), (7, 1.5), (8, 4), (8, 8), (7, 10.5), (4, 12), (1, 10.5),
      (0, 8), (0, 4), (1, 1.5), (4, 0)]
GLYPHS = {
    "A": [[(0, 12), (4, 0), (8, 12)], [(1.7, 8), (6.3, 8)]],
    "B": [[(1, 0), (1, 12)], [(1, 0), (5, 0), (7, 2), (7, 4), (5, 6), (1, 6)],
          [(5, 6), (7.5, 8), (7.5, 10.5), (5, 12), (1, 12)]],
    "C": [[(7.5, 2.5), (5.5, 0.5), (2.5, 0.5), (0.5, 3), (0.5, 9),
           (2.5, 11.5), (5.5, 11.5), (7.5, 9.5)]],
    "D": [[(1, 0), (1, 12)], [(1, 0), (4.5, 0), (7.5, 3), (7.5, 9),
                               (4.5, 12), (1, 12)]],
    "E": [[(7, 0), (1, 0), (1, 12), (7, 12)], [(1, 6), (5.5, 6)]],
    "F": [[(7, 0), (1, 0), (1, 12)], [(1, 6), (5.5, 6)]],
    "G": [[(7.5, 2.5), (5.5, 0.5), (2.5, 0.5), (0.5, 3), (0.5, 9),
           (2.5, 11.5), (5.5, 11.5), (7.5, 9.5)], [(4.5, 7), (8, 7), (8, 11)]],
    "H": [[(1, 0), (1, 12)], [(7, 0), (7, 12)], [(1, 6), (7, 6)]],
    "I": [[(4, 0), (4, 12)], [(1.5, 0), (6.5, 0)], [(1.5, 12), (6.5, 12)]],
    "J": [[(7, 0), (7, 9), (5, 12), (2, 12), (0.5, 9.5)]],
    "K": [[(1, 0), (1, 12)], [(7, 0), (1.5, 6.5)], [(3, 5), (7.5, 12)]],
    "L": [[(1, 0), (1, 12), (7, 12)]],
    "M": [[(0.5, 12), (0.5, 0), (4, 7), (7.5, 0), (7.5, 12)]],
    "N": [[(1, 12), (1, 0), (7, 12), (7, 0)]],
    "O": [_O],
    "P": [[(1, 12), (1, 0), (5.5, 0), (7.5, 2), (7.5, 4.5), (5.5, 6.5),
           (1, 6.5)]],
    "Q": [_O, [(5, 9), (8.5, 13)]],
    "R": [[(1, 12), (1, 0), (5.5, 0), (7.5, 2), (7.5, 4.5), (5.5, 6.5),
           (1, 6.5)], [(4.5, 6.5), (7.5, 12)]],
    "S": [[(7.5, 2.5), (5.5, 0.3), (2.5, 0.3), (0.8, 2.5), (1.5, 5),
           (6.5, 7), (7.2, 9.5), (5.5, 11.7), (2.5, 11.7), (0.5, 9.5)]],
    "T": [[(0, 0), (8, 0)], [(4, 0), (4, 12)]],
    "U": [[(1, 0), (1, 8.5), (2.5, 11.5), (5.5, 11.5), (7, 8.5), (7, 0)]],
    "V": [[(0, 0), (4, 12), (8, 0)]],
    "W": [[(0, 0), (1.8, 12), (4, 4), (6.2, 12), (8, 0)]],
    "X": [[(0.5, 0), (7.5, 12)], [(7.5, 0), (0.5, 12)]],
    "Y": [[(0, 0), (4, 5.5), (8, 0)], [(4, 5.5), (4, 12)]],
    "Z": [[(0.5, 0), (7.5, 0), (0.5, 12), (7.5, 12)]],
    "0": [_O],
    "1": [[(2, 2.5), (5, 0), (5, 12)], [(2, 12), (7, 12)]],
    "2": [[(1, 2.5), (3, 0.3), (6, 0.3), (7.5, 2.5), (7, 5), (1, 12),
           (7.5, 12)]],
    "3": [[(1, 1.5), (4, 0), (6.5, 1.5), (6.5, 4.5), (4, 6), (1, 6)],
          [(4, 6), (7, 7.5), (7, 10.5), (4, 12), (1, 10.5)]],
    "4": [[(5.5, 12), (5.5, 0), (0.5, 8.5), (8, 8.5)]],
    "5": [[(7, 0), (1.5, 0), (1.5, 5), (5.5, 4.5), (7.5, 6.5), (7, 10.5),
           (4, 12), (1, 10.5)]],
    "6": [[(7, 2), (4, 0.3), (1.5, 3), (1, 8), (2.5, 11.5), (5.5, 11.5),
           (7.5, 9), (6.5, 6), (3.5, 5.5), (1.2, 7.5)]],
    "7": [[(0.5, 0), (7.5, 0), (4, 12)]],
    "8": [[(4, 6), (1.5, 4.5), (2, 1.5), (4, 0), (6, 1.5), (6.5, 4.5),
           (4, 6), (1.2, 8), (1.8, 11), (4, 12), (6.2, 11), (6.8, 8),
           (4, 6)]],
    "9": [[(1, 10), (4, 11.7), (6.5, 9), (7, 4), (5.5, 0.5), (2.5, 0.5),
           (0.5, 3), (1.5, 6), (4.5, 6.5), (6.8, 4.5)]],
    ".": [[(4, 11), (4, 12)]],
    ":": [[(4, 3), (4, 4)], [(4, 10), (4, 11)]],
    "-": [[(1, 6), (7, 6)]],
    "_": [[(0.5, 12.6), (7.5, 12.6)]],
    "!": [[(4, 0), (4, 8)], [(4, 11), (4, 12)]],
    "'": [[(4, 0), (3.5, 3)]],
    "?": [[(1, 2.5), (3, 0.3), (6, 0.3), (7.5, 2.5), (4, 6), (4, 8)],
          [(4, 11), (4, 12)]],
    ",": [[(4.5, 10), (3.5, 13)]],
    "\u2260": [[(1, 4), (7, 4)], [(1, 8.5), (7, 8.5)], [(6.5, 1), (1.5, 11.5)]],
    " ": [],
}
ADVANCE = 9.3


def text_width(s, size):
    return len(s) * ADVANCE * size / 12.0


def text(cx, cy, s, size, fill, rot=0.0, spacing=1.35):
    """Centred marker-style lettering; size = cap height in design px.
    Lowercase renders as small caps. rot in radians (screen coords)."""
    lines = s.split("\n")
    lh = size * spacing
    ca, sa = math.cos(rot), math.sin(rot)
    stroke = max(2.2, size * 0.17)
    for li, ln in enumerate(lines):
        w = text_width(ln, size)
        x_start = -w / 2.0
        y_top = -lh * len(lines) / 2.0 + li * lh + (lh - size) / 2.0
        for ci, ch in enumerate(ln):
            small = ch.islower()
            glyph = GLYPHS.get(ch.upper(), [])
            gs = size * (0.72 if small else 1.0) / 12.0
            gx = x_start + ci * ADVANCE * size / 12.0
            gy = y_top + (size - 12 * gs)  # baseline aligned
            for stroke_pts in glyph:
                pts = []
                for gx_pt, gy_pt in stroke_pts:
                    lx = gx + gx_pt * gs
                    ly = gy + gy_pt * gs
                    pts.append((cx + lx * ca - ly * sa,
                                cy + lx * sa + ly * ca))
                thick_line(pts, fill, stroke * (0.8 if small else 1.0))


# ----------------------------------------------------------------- scene
def draw_room():
    rect((0, 0, 1024, 1024), WALL)
    # interrogation lamp light cone, two nested tones
    fill_poly([(512, -40), (120, 700), (904, 700)], CONE)
    fill_poly([(512, -40), (280, 700), (744, 700)], CONE_IN)
    # wall panels / tiles
    for x in range(0, 1025, 128):
        line([(x, 0), (x, 648)], fill=WALL_D, width=3)
    for y in range(0, 649, 108):
        line([(0, y), (1024, y)], fill=WALL_D, width=3)
    poly([(452, 0), (572, 0), (612, 74), (412, 74)], (38, 38, 44))
    ell((486, 58, 538, 104), YELLOW, width=4)
    # window with moon, left
    rrect((36, 54, 252, 318), 14, (18, 34, 58), width=7)
    line([(144, 54), (144, 318)], width=6)
    line([(36, 186), (252, 186)], width=6)
    ell((176, 84, 228, 136), (245, 240, 200), outline=None)
    ell((158, 76, 208, 128), (18, 34, 58), outline=None)
    for _ in range(26):
        x, y = rng.uniform(48, 240), rng.uniform(66, 306)
        ell((x, y, x + 4, y + 4), (230, 238, 255), outline=None)
    # clock: 3:07
    ell((842, 44, 972, 174), PAPER, width=7)
    for a in range(0, 360, 30):
        x0 = 907 + 52 * math.sin(math.radians(a))
        y0 = 109 - 52 * math.cos(math.radians(a))
        x1 = 907 + 60 * math.sin(math.radians(a))
        y1 = 109 - 60 * math.cos(math.radians(a))
        line([(x0, y0), (x1, y1)], width=4)
    line([(907, 109), (907 + 34 * math.sin(math.radians(93.5)),
          109 - 34 * math.cos(math.radians(93.5)))], width=8)
    line([(907, 109), (907 + 48 * math.sin(math.radians(42)),
          109 - 48 * math.cos(math.radians(42)))], width=6)
    ell((899, 101, 915, 117), MUG, outline=None)
    text(907, 200, "3:07", 28, PAPER)
    # sticky note: the history (slightly crooked)
    rot = math.radians(-5)
    rrect((578, 42, 822, 218), 8, YELLOW, width=4, rot=rot)
    text(700, 138, "MUG \u2260 CAT TOY\n- ME, YESTERDAY", 20, INK, rot=rot,
         spacing=1.5)
    ell((682, 40, 718, 72), MUG, width=3)
    # shelf with jars, right of window
    rrect((272, 286, 470, 304), 6, TABLE_D, width=4)
    for x, h, c in [(292, 62, (196, 84, 60)), (352, 84, (90, 150, 140)),
                    (416, 54, (230, 180, 80))]:
        rrect((x, 286 - h, x + 42, 286), 8, c, width=4)
        rrect((x + 4, 286 - h - 12, x + 38, 286 - h + 4), 4, INK, width=3)
    # table
    rect((0, 648, 1024, 1024), TABLE)
    line([(0, 648), (1024, 648)], width=7)
    for y in (716, 792, 868, 944):
        line([(0, y), (1024, y)], fill=TABLE_D, width=4)
    for _ in range(46):
        x, y = rng.uniform(10, 1010), rng.uniform(662, 1006)
        ln = rng.uniform(28, 110)
        line([(x, y), (x + ln, y)], fill=TABLE_D, width=2)


def draw_laptop():
    # splashed laptop behind the puddle: the stakes
    poly([(648, 700), (668, 520), (934, 520), (952, 700)], (52, 56, 66),
         width=6)
    poly([(672, 682), (688, 540), (912, 540), (928, 682)], (226, 238, 246),
         width=4)
    text(822, 570, "thesis_FINAL2", 20, INK)
    rrect((742, 598, 894, 640), 8, MUG, width=4)
    text(818, 620, "UNSAVED", 26, WHITE)
    # coffee splash across the screen
    for cx, cy, r in [(700, 560, 15), (716, 664, 11), (908, 606, 12),
                      (862, 664, 9), (806, 552, 8)]:
        ell((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), COFFEE,
            outline=None)
    line([(700, 566), (696, 606)], fill=COFFEE, width=6)
    line([(896, 582), (900, 622)], fill=COFFEE, width=6)
    # keyboard base
    poly([(632, 700), (968, 700), (992, 744), (608, 744)], (70, 76, 88),
         width=6)
    for r in range(2):
        for i in range(9):
            x = 662 + i * 34
            rrect((x, 708 + r * 16, x + 24, 720 + r * 16), 3,
                  (40, 44, 54), outline=None)


def draw_cat():
    # tail curled around the right side, tip dipped in coffee
    arc((470, 742, 742, 946), -30, 190, fill=INK, width=50)
    arc((470, 742, 742, 946), -30, 190, fill=CAT_D, width=42)
    ell((664, 842, 736, 902), COFFEE, width=4)
    # body, sitting bolt upright
    ell((196, 452, 608, 918), CAT, width=7)
    ell((282, 560, 522, 900), CREAM, outline=None)
    # haunches + feet
    ell((168, 742, 330, 916), CAT, width=6)
    ell((474, 742, 636, 916), CAT, width=6)
    ell((196, 862, 338, 922), CAT_L, width=6)
    ell((466, 862, 608, 922), CAT_L, width=6)
    for x in (248, 282, 518, 552):
        line([(x, 884), (x, 908)], width=4)
    # body stripes
    for x, y in [(226, 560), (216, 640), (578, 560), (588, 640)]:
        arc((x - 34, y - 18, x + 34, y + 30), 20, 160, fill=CAT_D, width=10)
    # flattened guilty ears, pointing sideways
    poly([(244, 252), (84, 286), (158, 386), (254, 372)], CAT, width=7)
    poly([(560, 252), (720, 286), (646, 386), (550, 372)], CAT, width=7)
    poly([(226, 282), (138, 300), (184, 356)], PINK, outline=None)
    poly([(578, 282), (666, 300), (620, 356)], PINK, outline=None)
    # head
    ell((182, 176, 622, 560), CAT, width=7)
    # forehead stripes
    for x in (332, 402, 472):
        line([(x, 196), (x - 6, 252)], fill=CAT_D, width=13)
    # cheek stripes
    for y in (392, 436):
        line([(196, y), (262, y + 12)], fill=CAT_D, width=10)
        line([(608, y), (542, y + 12)], fill=CAT_D, width=10)
    # muzzle
    ell((292, 400, 512, 536), CREAM, outline=None)
    # raised inner brows: the guilt
    line([(258, 306), (362, 272)], width=12)
    line([(546, 306), (442, 272)], width=12)
    # eyes slid hard LEFT, away from the mug
    ell((258, 308, 378, 414), WHITE, width=6)
    ell((426, 308, 546, 414), WHITE, width=6)
    ell((264, 342, 302, 386), INK, outline=None)      # tiny pupils, far left
    ell((432, 342, 470, 386), INK, outline=None)
    ell((272, 350, 284, 364), WHITE, outline=None)
    ell((440, 350, 452, 364), WHITE, outline=None)
    # heavy guilty eyelids
    arc((258, 296, 378, 400), 180, 360, fill=CAT_D, width=14)
    arc((426, 296, 546, 400), 180, 360, fill=CAT_D, width=14)
    # nose + wavy mouth
    poly([(378, 430), (426, 430), (402, 458)], PINK, width=4)
    left = [(402 - i * 2.2, 482 + 9 * math.sin(i / 5.0)) for i in range(34)]
    right = [(402 + i * 2.2, 482 + 9 * math.sin(i / 5.0)) for i in range(34)]
    line(left, width=6)
    line(right, width=6)
    line([(402, 458), (402, 480)], width=5)
    # one fang of shame
    poly([(352, 492), (372, 492), (362, 520)], WHITE, width=3)
    # whiskers, drooping
    for dy in (-16, 4, 24):
        line([(300, 452 + dy), (150, 470 + dy * 2)], width=4)
        line([(504, 452 + dy), (654, 470 + dy * 2)], width=4)
    # sweat drops
    droplet(140, 420, 16)
    droplet(668, 420, 18)
    droplet(700, 500, 13)
    # coffee print on the chest: he was THERE
    paw_print(402, 596, 26, 18)


def draw_sign_and_paws():
    # the defence, held up front, slightly crooked
    rot = math.radians(4)
    rrect((204, 648, 568, 842), 14, PAPER, width=6, rot=rot)
    text(402, 745, "THE MUG\nJUMPED.", 54, INK, rot=rot, spacing=1.25)
    # left paw gripping the sign's edge, toe beans showing
    ell((158, 718, 240, 798), CAT_L, width=6)
    for x, y in [(182, 740), (206, 734), (224, 746)]:
        ell((x - 9, y - 9, x + 9, y + 9), PINK, width=3)
    ell((186, 758, 220, 788), PINK, width=3)
    # right paw still raised toward the mug, dripping coffee
    line([(560, 640), (668, 566)], fill=INK, width=64)
    line([(560, 640), (668, 566)], fill=CAT, width=56)
    ell((628, 512, 724, 608), CAT_L, width=6)
    for x, y in [(652, 536), (684, 528), (706, 548)]:
        ell((x - 13, y - 13, x + 13, y + 13), PINK, width=3)
    ell((660, 556, 700, 596), PINK, width=3)
    ell((650, 600, 716, 632), COFFEE, outline=None)   # coffee-soaked paw
    droplet(664, 676, 11, fill=COFFEE_L)
    droplet(706, 700, 9, fill=COFFEE_L)


def draw_mug_and_spill():
    # spreading puddle, still moving
    ell((548, 796, 1006, 948), COFFEE, width=5)
    ell((596, 818, 950, 922), COFFEE_L, outline=None)
    ell((660, 838, 880, 900), (140, 92, 50), outline=None)
    for cx, cy, r in [(560, 930, 20), (986, 812, 16), (912, 946, 14),
                      (620, 786, 12)]:
        ell((cx - r, cy - r * 0.55, cx + r, cy + r * 0.55), COFFEE,
            outline=None)
    # splash droplets mid-air
    for _ in range(22):
        x = rng.uniform(640, 960)
        y = rng.uniform(700, 820)
        r = rng.uniform(3, 8)
        ell((x - r, y - r, x + r, y + r), COFFEE_L, outline=None)
    # mug on its side, mouth toward viewer-left, still pouring.
    # Drawn directly in scene space, tilted so the mouth dips low.
    rot = math.radians(-16)
    ca, sa = math.cos(rot), math.sin(rot)
    mcx, mcy = 822, 762          # mug centre

    def mp(dx, dy):
        return (mcx + dx * ca - dy * sa, mcy + dx * sa + dy * ca)

    # handle, now on top
    handle = [mp(58 + 52 * math.cos(t), -62 + 52 * math.sin(t))
              for t in [math.radians(a) for a in range(-70, 251, 10)]]
    thick_line(handle, INK, 30)
    thick_line(handle, MUG_D, 18)
    # body
    body = [mp(x, y) for x, y in
            [(p[0] - 822, p[1] - 762)
             for p in rrect_pts((722, 686, 922, 838), 26)]]
    fill_poly(body, MUG)
    thick_line(body, INK, 7, closed=True)
    # cream band with the accusation
    band = [mp(-100, -14), mp(100, -14), mp(100, 34), mp(-100, 34)]
    fill_poly(band, PAPER)
    tx, ty = mp(24, 10)
    text(tx, ty, "BEST HUMAN", 22, INK, rot=rot)
    # open mouth ellipse with coffee inside
    mx, my = mp(-100, 0)
    mouth = ellipse_pts(mx, my, 32, 76, rot)
    fill_poly(mouth, (120, 70, 40))
    thick_line(mouth, INK, 7, closed=True)
    fill_poly(ellipse_pts(mx, my, 20, 58, rot), COFFEE)
    # stream of coffee still pouring out of the mouth
    poly([(688, 812), (730, 800), (756, 884), (648, 884)], COFFEE_L,
         outline=None)
    steam(668, 812, 0.65)
    # paw-print trail: puddle -> cat. Case closed.
    for cx, cy, r, a in [(596, 918, 19, -30), (520, 888, 19, 24),
                         (452, 920, 18, -18)]:
        paw_print(cx, cy, r, a)


# ---------------------------------------------------------------- output
def downsample():
    """2x box downsample of buf to a 1024x1024 RGB bytearray."""
    out = bytearray(1024 * 1024 * 3)
    stride = W * 3
    for y in range(1024):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * 1024 * 3
        for x in range(1024):
            i = r0 + x * 6
            j = r1 + x * 6
            out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2
            out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1]
                          + buf[j + 4]) >> 2
            out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2]
                          + buf[j + 5]) >> 2
            o += 3
    return out


def png_bytes(rgb):
    raw = bytearray()
    row = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * row:(y + 1) * row]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_room()
    draw_laptop()
    draw_cat()
    draw_mug_and_spill()
    draw_sign_and_paws()
    # caption banner: the kicker
    rect((0, 934, 1024, 1024), (24, 22, 30))
    line([(0, 934), (1024, 934)], fill=YELLOW, width=6)
    text(512, 980, "HE HAS REQUESTED A LAWYER.", 46, PAPER)
    # seeded paper grain (2x2 device blocks, subtle after downsample)
    for _ in range(16000):
        x = rng.randrange(W - 1)
        y = rng.randrange(H - 1)
        v = rng.randrange(14, 40)
        for dy in (0, 1):
            i = ((y + dy) * W + x) * 3
            for k in range(6):
                buf[i + k] = min(255, buf[i + k] + v)
    data = png_bytes(downsample())
    out_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR")
               or ("/output" if os.path.isdir("/output")
                   else os.path.join(os.getcwd(), "output")))
    os.makedirs(out_dir, exist_ok=True)
    # clear the CONTENTS only -- /output itself is a mount point
    for name in os.listdir(out_dir):
        path = os.path.join(out_dir, name)
        if os.path.isfile(path) or os.path.islink(path):
            os.remove(path)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()
