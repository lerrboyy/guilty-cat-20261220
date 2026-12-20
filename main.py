#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

Draws one 1024x1024 PNG with PIL only: a dramatically guilty orange tabby
sitting bolt upright at a kitchen table at 3:07 AM, holding a sign that
reads "THE MUG JUMPED.", while a freshly knocked-over mug pours coffee
across the table, paw prints lead from the puddle to the cat, and a
splashed laptop shows an unsaved thesis. Caption: "HE HAS REQUESTED A
LAWYER."

Deterministic: all grain/splash randomness is seeded. Writes
/output/entry.png when /output exists, else ./output/entry.png.
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

S = 2                      # supersample factor; design space is 1024x1024
W = H = 1024 * S
rng = random.Random(20261220)

# palette
INK = (43, 32, 28)
WALL = (31, 64, 66)
WALL_D = (24, 50, 52)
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


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def font(size, bold=True):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
    for path in names:
        if os.path.exists(path):
            return ImageFont.truetype(path, sc(size))
    try:
        return ImageFont.load_default(size=sc(size))
    except TypeError:
        return ImageFont.load_default()


def text(d, xy, s, size, fill, bold=True, anchor="mm", spacing=4):
    d.multiline_text((sc(xy[0]), sc(xy[1])), s, font=font(size, bold),
                     fill=fill, anchor=anchor, align="center",
                     spacing=sc(spacing))


def ell(d, b, fill, outline=INK, width=5):
    d.ellipse(box(*b), fill=fill, outline=outline, width=sc(width))


def rrect(d, b, r, fill, outline=INK, width=5):
    d.rounded_rectangle(box(*b), radius=sc(r), fill=fill,
                        outline=outline, width=sc(width))


def line(d, pts, fill=INK, width=5):
    d.line([(sc(x), sc(y)) for x, y in pts], fill=fill,
           width=sc(width), joint="curve")


def poly(d, pts, fill, outline=INK, width=5):
    p = [(sc(x), sc(y)) for x, y in pts]
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=sc(width), joint="curve")


def arc(d, b, a0, a1, fill=INK, width=5):
    d.arc(box(*b), a0, a1, fill=fill, width=sc(width))


def droplet(d, cx, cy, r, fill=BLUE):
    poly(d, [(cx, cy - r * 1.5), (cx - r, cy + r * 0.4),
             (cx + r, cy + r * 0.4)], fill, outline=None)
    ell(d, (cx - r, cy - r * 0.2, cx + r, cy + r * 1.1), fill, outline=None)


def paw_print(d, cx, cy, r, angle, fill=COFFEE):
    """One coffee paw print: main pad plus four toe beans, rotated."""
    layer = Image.new("RGBA", (sc(r * 4), sc(r * 4)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    c = sc(r * 2)
    ld.ellipse([c - sc(r), c - sc(r * 0.25), c + sc(r), c + sc(r * 1.05)],
               fill=fill + (235,))
    for dx, dy, tr in [(-1.05, -0.55, 0.42), (-0.38, -0.95, 0.46),
                       (0.38, -0.95, 0.46), (1.05, -0.55, 0.42)]:
        ld.ellipse([c + sc((dx - tr) * r), c + sc((dy - tr) * r),
                    c + sc((dx + tr) * r), c + sc((dy + tr) * r)],
                   fill=fill + (235,))
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=False)
    return layer, (int(sc(cx) - c), int(sc(cy) - c))


def steam(d, cx, cy, scale=1.0):
    for dx in (-26, 0, 26):
        pts = []
        for i in range(21):
            t = i / 20.0
            pts.append((cx + dx * scale + math.sin(t * 5.2 + dx) * 9 * scale,
                        cy - t * 74 * scale))
        line(d, pts, fill=(235, 245, 245), width=max(3, int(5 * scale)))


def draw_room(img, d):
    d.rectangle(box(0, 0, 1024, 1024), fill=WALL)
    # wall panels / tiles
    for x in range(0, 1025, 128):
        line(d, [(x, 0), (x, 648)], fill=WALL_D, width=3)
    for y in range(0, 649, 108):
        line(d, [(0, y), (1024, y)], fill=WALL_D, width=3)
    # hanging lamp glow over the table (interrogation light)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon([(sc(512), sc(-40)), (sc(120), sc(700)), (sc(904), sc(700))],
               fill=(255, 226, 150, 46))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img)
    poly(d, [(452, 0), (572, 0), (612, 74), (412, 74)], (38, 38, 44))
    ell(d, (486, 58, 538, 104), YELLOW, width=4)
    # window with moon, left
    rrect(d, (36, 54, 252, 318), 14, (18, 34, 58), width=7)
    line(d, [(144, 54), (144, 318)], width=6)
    line(d, [(36, 186), (252, 186)], width=6)
    ell(d, (176, 84, 228, 136), (245, 240, 200), outline=None)
    ell(d, (158, 76, 208, 128), (18, 34, 58), outline=None)
    for _ in range(26):
        x, y = rng.uniform(48, 240), rng.uniform(66, 306)
        ell(d, (x, y, x + 4, y + 4), (230, 238, 255), outline=None)
    # clock: 3:07
    ell(d, (842, 44, 972, 174), PAPER, width=7)
    for a in range(0, 360, 30):
        x0 = 907 + 52 * math.sin(math.radians(a))
        y0 = 109 - 52 * math.cos(math.radians(a))
        x1 = 907 + 60 * math.sin(math.radians(a))
        y1 = 109 - 60 * math.cos(math.radians(a))
        line(d, [(x0, y0), (x1, y1)], width=4)
    line(d, [(907, 109), (907 + 34 * math.sin(math.radians(93.5)),
              109 - 34 * math.cos(math.radians(93.5)))], width=8)
    line(d, [(907, 109), (907 + 48 * math.sin(math.radians(42)),
              109 - 48 * math.cos(math.radians(42)))], width=6)
    ell(d, (899, 101, 915, 117), MUG, outline=None)
    text(d, (907, 198), "3:07", 28, PAPER)
    # sticky note: the history
    note = Image.new("RGBA", (sc(244), sc(176)), (0, 0, 0, 0))
    nd = ImageDraw.Draw(note)
    nd.rounded_rectangle([sc(6), sc(6), sc(238), sc(170)], radius=sc(8),
                         fill=YELLOW + (255,), outline=INK, width=sc(4))
    nd.multiline_text((sc(122), sc(88)), "mug \u2260 cat toy\n\u2014 me, yesterday",
                      font=font(23), fill=INK, anchor="mm", align="center",
                      spacing=sc(9))
    nd.ellipse([sc(104), sc(2), sc(140), sc(32)], fill=MUG + (255,),
               outline=INK, width=sc(3))
    note = note.rotate(5, resample=Image.BICUBIC, expand=True)
    img.paste(note, (sc(578), sc(42)), note)
    d = ImageDraw.Draw(img)
    # shelf with jars, right of window
    rrect(d, (272, 286, 470, 304), 6, TABLE_D, width=4)
    for x, h, c in [(292, 62, (196, 84, 60)), (352, 84, (90, 150, 140)),
                    (416, 54, (230, 180, 80))]:
        rrect(d, (x, 286 - h, x + 42, 286), 8, c, width=4)
        rrect(d, (x + 4, 286 - h - 12, x + 38, 286 - h + 4), 4, INK, width=3)
    # table
    d.rectangle(box(0, 648, 1024, 1024), fill=TABLE)
    line(d, [(0, 648), (1024, 648)], width=7)
    for y in (716, 792, 868, 944):
        line(d, [(0, y), (1024, y)], fill=TABLE_D, width=4)
    for _ in range(46):
        x, y = rng.uniform(10, 1010), rng.uniform(662, 1006)
        ln = rng.uniform(28, 110)
        line(d, [(x, y), (x + ln, y)], fill=TABLE_D, width=2)
    return d


def draw_laptop(d):
    # splashed laptop behind the puddle: the stakes
    poly(d, [(648, 700), (668, 520), (934, 520), (952, 700)], (52, 56, 66),
         width=6)
    poly(d, [(672, 682), (688, 540), (912, 540), (928, 682)], (226, 238, 246),
         width=4)
    text(d, (818, 584), "thesis_FINAL2", 25, INK)
    rrect(d, (738, 612, 896, 656), 8, MUG, width=4)
    text(d, (817, 635), "UNSAVED", 29, WHITE)
    # coffee splash across the screen
    for cx, cy, r in [(700, 560, 15), (716, 664, 11), (908, 606, 12),
                      (862, 664, 9), (806, 552, 8)]:
        ell(d, (cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), COFFEE,
            outline=None)
    line(d, [(700, 566), (696, 606)], fill=COFFEE, width=6)
    line(d, [(896, 582), (900, 622)], fill=COFFEE, width=6)
    # keyboard base
    poly(d, [(632, 700), (968, 700), (992, 744), (608, 744)], (70, 76, 88),
         width=6)
    for r in range(2):
        for i in range(9):
            x = 662 + i * 34
            rrect(d, (x, 708 + r * 16, x + 24, 720 + r * 16), 3,
                  (40, 44, 54), outline=None)


def draw_cat(img, d):
    # tail curled around the right side, tip dipped in coffee
    arc(d, (470, 742, 742, 946), -30, 190, fill=CAT_D, width=44)
    arc(d, (470, 742, 742, 946), -30, 190, fill=INK, width=3)
    ell(d, (664, 842, 736, 902), COFFEE, width=4)
    # body, sitting bolt upright
    ell(d, (196, 452, 608, 918), CAT, width=7)
    ell(d, (282, 560, 522, 900), CREAM, outline=None)
    # haunches + feet
    ell(d, (168, 742, 330, 916), CAT, width=6)
    ell(d, (474, 742, 636, 916), CAT, width=6)
    ell(d, (196, 862, 338, 922), CAT_L, width=6)
    ell(d, (466, 862, 608, 922), CAT_L, width=6)
    for x in (248, 282, 518, 552):
        line(d, [(x, 884), (x, 908)], width=4)
    # body stripes
    for x, y in [(226, 560), (216, 640), (578, 560), (588, 640)]:
        arc(d, (x - 34, y - 18, x + 34, y + 30), 20, 160, fill=CAT_D, width=10)
    # flattened guilty ears, pointing sideways
    poly(d, [(244, 252), (84, 286), (158, 386), (254, 372)], CAT, width=7)
    poly(d, [(560, 252), (720, 286), (646, 386), (550, 372)], CAT, width=7)
    poly(d, [(226, 282), (138, 300), (184, 356)], PINK, outline=None)
    poly(d, [(578, 282), (666, 300), (620, 356)], PINK, outline=None)
    # head
    ell(d, (182, 176, 622, 560), CAT, width=7)
    # forehead stripes
    for x in (332, 402, 472):
        line(d, [(x, 196), (x - 6, 252)], fill=CAT_D, width=13)
    # cheek stripes
    for y in (392, 436):
        line(d, [(196, y), (262, y + 12)], fill=CAT_D, width=10)
        line(d, [(608, y), (542, y + 12)], fill=CAT_D, width=10)
    # muzzle
    ell(d, (292, 400, 512, 536), CREAM, outline=None)
    # raised inner brows: the guilt
    line(d, [(258, 306), (362, 272)], width=12)
    line(d, [(546, 306), (442, 272)], width=12)
    # eyes slid hard LEFT, away from the mug
    ell(d, (258, 308, 378, 414), WHITE, width=6)
    ell(d, (426, 308, 546, 414), WHITE, width=6)
    ell(d, (264, 342, 302, 386), INK, outline=None)      # tiny pupils, far left
    ell(d, (432, 342, 470, 386), INK, outline=None)
    ell(d, (272, 350, 284, 364), WHITE, outline=None)
    ell(d, (440, 350, 452, 364), WHITE, outline=None)
    # heavy guilty eyelids
    arc(d, (258, 296, 378, 400), 180, 360, fill=CAT_D, width=14)
    arc(d, (426, 296, 546, 400), 180, 360, fill=CAT_D, width=14)
    # nose + wavy mouth
    poly(d, [(378, 430), (426, 430), (402, 458)], PINK, width=4)
    pts = [(402 + 52 * math.sin(t * math.pi), 478 + 10 * math.sin(t * 6.28))
           for t in [i / 40 for i in range(41)]]
    # wavy mouth drawn as two sine halves from centre
    left = [(402 - i * 2.2, 482 + 9 * math.sin(i / 5.0)) for i in range(34)]
    right = [(402 + i * 2.2, 482 + 9 * math.sin(i / 5.0)) for i in range(34)]
    line(d, left, width=6)
    line(d, right, width=6)
    line(d, [(402, 458), (402, 480)], width=5)
    # one fang of shame
    poly(d, [(352, 492), (372, 492), (362, 520)], WHITE, width=3)
    # whiskers, drooping
    for dy in (-16, 4, 24):
        line(d, [(300, 452 + dy), (150, 470 + dy * 2)], width=4)
        line(d, [(504, 452 + dy), (654, 470 + dy * 2)], width=4)
    # sweat drops
    droplet(d, 140, 420, 16)
    droplet(d, 668, 420, 18)
    droplet(d, 700, 500, 13)
    # coffee print on the chest: he was THERE
    layer, pos = paw_print(d, 402, 596, 26, 18)
    img.paste(layer, pos, layer)
    d = ImageDraw.Draw(img)
    return d


def draw_sign_and_paws(img, d):
    # the defence, held up front
    sign = Image.new("RGBA", (sc(380), sc(210)), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sign)
    sd.rounded_rectangle([sc(8), sc(8), sc(372), sc(202)], radius=sc(14),
                         fill=PAPER + (255,), outline=INK, width=sc(6))
    sd.multiline_text((sc(190), sc(104)), "THE MUG\nJUMPED.",
                      font=font(58), fill=INK, anchor="mm", align="center",
                      spacing=sc(6))
    sign = sign.rotate(-4, resample=Image.BICUBIC, expand=True)
    img.paste(sign, (sc(196), sc(640)), sign)
    d = ImageDraw.Draw(img)
    # left paw gripping the sign, toe beans showing
    ell(d, (172, 712, 260, 796), CAT_L, width=6)
    for x, y in [(196, 734), (222, 728), (242, 740)]:
        ell(d, (x - 9, y - 9, x + 9, y + 9), PINK, width=3)
    ell(d, (200, 752, 236, 784), PINK, width=3)
    # right paw still raised toward the mug, dripping coffee
    line(d, [(560, 640), (668, 566)], fill=CAT, width=58)
    line(d, [(560, 640), (668, 566)], fill=INK, width=3)
    ell(d, (628, 512, 724, 608), CAT_L, width=6)
    for x, y in [(652, 536), (684, 528), (706, 548)]:
        ell(d, (x - 13, y - 13, x + 13, y + 13), PINK, width=3)
    ell(d, (660, 556, 700, 596), PINK, width=3)
    ell(d, (640, 596, 724, 640), COFFEE, outline=None)   # coffee-soaked paw
    droplet(d, 664, 676, 11, fill=COFFEE_L)
    droplet(d, 706, 700, 9, fill=COFFEE_L)
    return d


def draw_mug_and_spill(img, d):
    # spreading puddle, still moving
    ell(d, (548, 796, 1006, 948), COFFEE, width=5)
    ell(d, (596, 818, 950, 922), COFFEE_L, outline=None)
    ell(d, (660, 838, 880, 900), (140, 92, 50), outline=None)
    for cx, cy, r in [(560, 930, 20), (986, 812, 16), (912, 946, 14),
                      (620, 786, 12)]:
        ell(d, (cx - r, cy - r * 0.55, cx + r, cy + r * 0.55), COFFEE,
            outline=None)
    # splash droplets mid-air
    for _ in range(22):
        x = rng.uniform(640, 960)
        y = rng.uniform(700, 820)
        r = rng.uniform(3, 8)
        ell(d, (x - r, y - r, x + r, y + r), COFFEE_L, outline=None)
    # mug on its side, mouth toward viewer-left, pouring
    mug = Image.new("RGBA", (sc(340), sc(300)), (0, 0, 0, 0))
    md = ImageDraw.Draw(mug)
    # handle (now on top)
    md.arc([sc(196), sc(18), sc(322), sc(150)], 300, 130, fill=INK,
           width=sc(30))
    md.arc([sc(196), sc(18), sc(322), sc(150)], 300, 130, fill=MUG_D,
           width=sc(18))
    # body
    md.rounded_rectangle([sc(60), sc(70), sc(292), sc(262)], radius=sc(26),
                         fill=MUG + (255,), outline=INK, width=sc(7))
    md.rectangle([sc(60), sc(150), sc(292), sc(196)], fill=PAPER + (255,))
    md.multiline_text((sc(196), sc(173)), "BEST HUMAN",
                      font=font(25), fill=INK, anchor="mm")
    # open mouth ellipse with coffee inside
    md.ellipse([sc(28), sc(66), sc(104), sc(266)], fill=(120, 70, 40, 255),
               outline=INK, width=sc(7))
    md.ellipse([sc(44), sc(92), sc(92), sc(240)], fill=COFFEE + (255,))
    mug = mug.resize((sc(272), sc(240)), Image.LANCZOS)
    mug = mug.rotate(18, resample=Image.BICUBIC, expand=True)
    img.paste(mug, (sc(662), sc(648)), mug)
    d = ImageDraw.Draw(img)
    # stream of coffee still pouring out
    poly(d, [(668, 812), (716, 812), (748, 884), (640, 884)], COFFEE_L,
         outline=None)
    steam(d, 716, 812, 0.75)
    # paw-print trail: puddle -> cat. Case closed.
    for cx, cy, r, a in [(596, 918, 19, -30), (520, 888, 19, 24),
                         (452, 920, 18, -18)]:
        layer, pos = paw_print(d, cx, cy, r, a)
        img.paste(layer, pos, layer)
    d = ImageDraw.Draw(img)
    return d


def main():
    img = Image.new("RGB", (W, H), WALL)
    d = ImageDraw.Draw(img)
    d = draw_room(img, d)
    draw_laptop(d)
    d = draw_cat(img, d)
    d = draw_mug_and_spill(img, d)
    d = draw_sign_and_paws(img, d)
    # caption banner: the kicker
    d.rectangle(box(0, 934, 1024, 1024), fill=(24, 22, 30))
    line(d, [(0, 934), (1024, 934)], fill=YELLOW, width=6)
    text(d, (512, 980), "HE HAS REQUESTED A LAWYER.", 52, PAPER)
    # seeded paper grain
    grain = Image.new("L", (W, H), 0)
    gp = grain.load()
    for _ in range(26000):
        gp[rng.randrange(W), rng.randrange(H)] = rng.randrange(14, 44)
    img = Image.composite(
        Image.new("RGB", (W, H), (255, 246, 225)), img, grain)
    img = img.resize((1024, 1024), Image.LANCZOS)
    out_dir = "/output" if os.path.isdir("/output") else os.path.join(
        os.getcwd(), "output")
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        path = os.path.join(out_dir, name)
        if os.path.isfile(path):
            os.remove(path)
    img.save(os.path.join(out_dir, "entry.png"), optimize=True)
    print("wrote", os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
