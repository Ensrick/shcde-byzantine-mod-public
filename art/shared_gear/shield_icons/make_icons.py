"""Designs common in 1181-1308 for the author to choose from (2026-09-27: "Collect designs and icons that would be
common around 1181 to 1308 and we can use them for the shields and icon bearer"; "Likewise good designs for the
Vrangian shields"). Each is drawn here from simple geometry: no image is traced or copied, the symbols themselves are
public domain. Sources, dates and ratings: README.md.

    py -3 art/shared_gear/shield_icons/make_icons.py [--out DIR] [--repo DIR]

It writes, beside this script:
- the shield emblems and the Varangian candidates: <name>.png, 1024 x 1024, one colour (white) on transparent, since
  the shield's field is the team colour and the emblem is its only painted part, with the same drawing as <name>.svg;
- the Icon Bearer's banner outline, banner_bandon.png and .svg (1024 x 512, white on transparent); its emblems are the
  shield emblems' PNGs, set in its square;
- the Icon Bearer's icons, icon_<name>.png and .svg in full colour: 560 x 760, the panel's painted field inside its
  gold frame (0.28 x 0.38 m at 2000 px/m), in the panel's colours (ib_common.build_icon);
- the sheets: contact_sheet.png (the shields), contact_sheet_icon_bearer.png (its banners and icons) and
  contact_sheet_varangian.png (its round-shield candidates beside the current raven).

Emblem space: y down, the canvas centre at (0, 0), its edge at 512. A "badge" emblem is centred on its box and scaled
so its farthest point is FIT from the centre, inside a round shield's rim; a "field" emblem is drawn in canvas units as
it stands (the Varangian ones keep clear of the boss in the middle). A cut makes a hole in the shape drawn just before
it. Icon space: y down, the field's centre at (0, 0), its edges at x = +-280 and y = +-380; shapes are painted in order.
"""

import argparse
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = next((p for p in HERE.parents if (p / "art" / "varangian").is_dir()), None)   # --repo overrides
SIZE, SS = 1024, 4                  # an emblem's size (px); supersampling
FIT = 440                            # a badge's farthest point from the centre (the canvas edge is 512)
ICON_W, ICON_H = 560, 760            # an icon's field (px): 0.28 x 0.38 m at 2000 px/m


def _srgb(c):
    return 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c


def srgb8(lin):
    """A linear colour as 8-bit sRGB, so a texture painted with it renders as the material did."""
    return tuple(round(255 * _srgb(c)) for c in lin)


# The contact sheet's fields: the game's red and blue team tints (palettes 1 and 2, runtime/preview/tools/
# preview_hoplite_team_colour.py) over the neutral albedo at the team mask's strength (art/vanguard/gear/
# prepare_kite_shield.py), in sRGB; the emblems in gold.
GOLD = (206, 170, 80)
PALETTE = {"red": (0.800, 0.109, 0.219), "blue": (0.058, 0.572, 0.831)}
TEAM_BASE, TEAM_STRENGTH = 0.67, 0.76
GAME_PX, BIG_PX, ZOOM = 30, 200, 4   # shield swatches: game size (a 0.5 m shield at 57.37 px/m is 29 px), large; zoom
VAR_PX = 47                          # the Varangian's shield at game size: its rim 0.812 m across at 57.37 px/m
VAR_BOSS, VAR_RIM = 146, 551         # radii of its boss plate (0.216 m) and rim (0.812 m) in canvas units (board 0.755 m)
IRON = (96, 96, 100)                 # the boss and rim on the sheet: a flat stand-in for rendered iron

# The icon panel's colours (ib_common.build_icon's materials), then ours for what the panel does not have yet.
FIELD, HALO = srgb8((0.07, 0.13, 0.42)), srgb8((0.86, 0.64, 0.20))
SKIN, ROBE = srgb8((0.80, 0.60, 0.45)), srgb8((0.52, 0.08, 0.08))
HAIR, HIMATION = srgb8((0.035, 0.02, 0.012)), srgb8((0.015, 0.025, 0.10))
ARMOUR, CHILD = srgb8((0.36, 0.22, 0.06)), srgb8((0.72, 0.30, 0.05))
PALE, WING = srgb8((0.72, 0.72, 0.70)), srgb8((0.50, 0.28, 0.07))


# --- drawing primitives: (kind, geometry, c), where c is True for a cut in an emblem, or a colour in an icon ---

def poly(pts, c=False):
    return ("poly", [(float(x), float(y)) for x, y in pts], c)


def circle(cx, cy, r, c=False):
    return ("circle", (float(cx), float(cy), float(r)), c)


def rect(x0, y0, x1, y1, c=False):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)


def ellipse(cx, cy, rx, ry, c=False):
    return poly(arc(cx, cy, rx, ry, 0, 360, 144)[:-1], c)


def bar(p, q, w, c=False):
    """A straight stroke w wide from p to q, its ends square across it."""
    (x0, y0), (x1, y1) = p, q
    d = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / d * w / 2, (x1 - x0) / d * w / 2
    return poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)


def band(path, w, c=False):
    """A stroke along a smooth open path: w wide, or w[i] wide at path[i]."""
    left, right = [], []
    for i, (x, y) in enumerate(path):
        (ax, ay), (bx, by) = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        d = math.hypot(bx - ax, by - ay)
        half = (w[i] if isinstance(w, (list, tuple)) else w) / 2
        nx, ny = -(by - ay) / d * half, (bx - ax) / d * half
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return poly(left + right[::-1], c)


def slant(xt, xb, y0, y1, sh):
    """A slanting stroke with level ends: its top edge from xt to xt + sh at y0, its bottom from xb to xb + sh at y1."""
    return poly([(xt, y0), (xt + sh, y0), (xb + sh, y1), (xb, y1)])


def arc(cx, cy, rx, ry, a0, a1, n=96):
    """Points on an ellipse from angle a0 to a1 (degrees; y down, so 90 is straight down)."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def spline(pts, n=12):
    """A smooth path through pts (Catmull-Rom), n steps per span."""
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(pts[-1])]


def radial(fn, n=1440):
    """A closed outline r = fn(theta) round the centre."""
    return [(fn(t) * math.cos(t), fn(t) * math.sin(t)) for t in (2 * math.pi * k / n for k in range(n))]


def rotate(pts, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def ring(r_out, r_in, cx=0, cy=0):
    return [circle(cx, cy, r_out), circle(cx, cy, r_in, c=True)]


def plus(a, reach):
    """An equal-armed cross: arms 2a wide reaching `reach` from the centre."""
    return [(-a, -reach), (a, -reach), (a, -a), (reach, -a), (reach, a), (a, a), (a, reach), (-a, reach), (-a, a),
            (-reach, a), (-reach, -a), (-a, -a)]


def steps(top, treads):
    """A stepped base under a cross: `treads` (half-width, height) from the top step down, starting at y = top."""
    right, y = [], top
    for w, h in treads:
        right += [(w, y), (w, y + h)]
        y += h
    return poly(right + [(-x, yy) for x, yy in reversed(right)])


def petals(n, r0, r1, half, turn=-90):
    """n pointed petals from radius r0 to r1, `half` wide at their widest, the first pointing at `turn` degrees."""
    upper = [(r0 + (r1 - r0) * u, half * math.sin(math.pi * u) ** 0.85) for u in (k / 48 for k in range(49))]
    petal = upper + [(x, -y) for x, y in reversed(upper[1:-1])]
    return [poly(rotate(petal, 360 / n * k + turn)) for k in range(n)]


# --- letters for IC XC NI KA: our own strokes, no font ---

LH, LS = 170, 46                     # letter height and stroke


def _sh(dx):
    """The level width of a slanting stroke that runs dx across the letter's height, for a stroke LS thick."""
    return LS * math.hypot(dx, LH) / LH


def letter(ch, x, y):
    """One capital with its box's top left at (x, y): (its strokes, its width)."""
    h, s = LH, LS
    if ch == "I":
        return [rect(x, y, x + s, y + h)], s
    if ch == "C":                                        # the lunate sigma: an open ring, the gap to the right
        r = (h - s) / 2
        return [band(arc(x + s / 2 + r, y + h / 2, r, r, 42, 318), s)], 2 * r + s - 12
    if ch == "X":
        w = 140
        sh = _sh(w - s)
        return [slant(x, x + w - sh, y, y + h, sh), slant(x + w - sh, x, y, y + h, sh)], w
    if ch == "N":
        w = 140
        sh = _sh(w - 2 * s)
        return [rect(x, y, x + s, y + h), rect(x + w - s, y, x + w, y + h), slant(x, x + w - sh, y, y + h, sh)], w
    if ch == "K":
        w = 132
        sh = _sh(w - s)
        return [rect(x, y, x + s, y + h), slant(x + w - sh, x + s * 0.4, y, y + h * 0.58, sh),
                slant(x + s * 0.4, x + w - sh, y + h * 0.42, y + h, sh)], w
    if ch == "A":
        w = 150
        sh = _sh(w / 2)
        top = x + (w - sh) / 2
        return [slant(top, x, y, y + h, sh), slant(top, x + w - sh, y, y + h, sh),
                rect(x + w * 0.24, y + h * 0.58, x + w * 0.76, y + h * 0.58 + s * 0.85)], w
    raise ValueError(ch)


def word(text, x, y, gap=24):
    ops = []
    for ch in text:
        strokes, w = letter(ch, x, y)
        ops += strokes
        x += w + gap
    return ops, x - gap


def word_width(text):
    return word(text, 0, 0)[1]


# --- the shield emblems ---

def greek_cross():
    return [poly(plus(100, 400))]


def flared_cross():
    c, e, reach = 68, 175, 400                           # half-width at the centre and at the ends; the arms' reach
    pts = []
    for k in range(4):
        pts += rotate([(-e, -reach), (e, -reach), (c, -c)], 90 * k)
    return [poly(pts)]


def ball_cross():
    return [poly(plus(60, 330))] + [circle(x, y, 100) for x, y in ((0, -345), (345, 0), (0, 345), (-345, 0))]


def four_discs_cross():
    return [poly(plus(75, 420))] + [circle(sx * 245, sy * 245, 105) for sx in (-1, 1) for sy in (-1, 1)]


def ic_xc_nika_cross():
    a, gap = 42, 34                                      # the cross's half-width; letters to cross
    ops = [poly(plus(a, 420))]
    for text, sx, sy in (("IC", -1, -1), ("XC", 1, -1), ("NI", -1, 1), ("KA", 1, 1)):
        w = word_width(text)
        x = a + gap if sx > 0 else -(a + gap) - w
        y = -(a + gap) - LH if sy < 0 else a + gap
        ops += word(text, x, y)[0]
    return ops


def calvary_cross():
    s = 62
    return [rect(-s, -440, s, 200), rect(-280, -190 - s, 280, -190 + s), steps(200, [(105, 62), (170, 62), (235, 62)])]


def patriarchal_cross():
    return [rect(-60, -440, 60, 440), rect(-165, -305, 165, -195), rect(-290, -110, 290, 10)]


def cross_crosslet():
    s, t, r = 46, 42, 58                                 # the cross's and the crosslets' half-widths; the pellets
    ops = [rect(-s, -420, s, 190), rect(-330, -150 - s, 330, -150 + s),
           rect(-105, -345 - t, 105, -345 + t)]                          # the top arm's crosslet
    for sx in (-1, 1):
        ops.append(rect(sx * 265 - t, -255, sx * 265 + t, -45))          # the side arms' crosslets
        ops.append(circle(sx * (330 + r * 0.75), -150, r))               # pellets at the side arms' tips
    ops.append(circle(0, -420 - r * 0.75, r))                             # and the top's
    ops.append(steps(190, [(110, 55), (175, 55), (240, 55)]))
    return ops


def chi_rho():
    """The X opened out (its arms 35 degrees off level) so the P's loop, right of the upright, stays clear of it."""
    w = 96
    return [bar((-330, -230), (330, 230), w), bar((330, -230), (-330, 230), w), rect(-w / 2, -446, w / 2, 440),
            band(arc(0, -300, 140, 100, -90, 90), 92)]


def iota_chi():
    ops = ring(455, 383)
    for deg in (90, 30, 150):
        dx, dy = 400 * math.cos(math.radians(deg)), 400 * math.sin(math.radians(deg))
        ops.append(bar((-dx, -dy), (dx, dy), 92))
    return ops


def staurogram():
    w = 96
    return [rect(-w / 2, -446, w / 2, 440), rect(-270, -50 - w / 2, 270, -50 + w / 2),
            band(arc(0, -300, 140, 100, -90, 90), 92)]


def rosette():
    return ring(445, 382) + petals(8, 60, 335, 54) + ring(88, 30)


def scalloped_sun():
    outer = radial(lambda t: 392 + 48 * abs(math.sin(12 * t)) ** 0.5)
    inner = radial(lambda t: 150 + 62 * abs(math.cos(2 * t)) ** 0.5)
    return [poly(outer), poly(inner, c=True), circle(0, 0, 64)]


def quartered():
    return [rect(-512, -512, 0, 0), rect(0, 0, 512, 512)]


# --- the Varangian's round shield: drawn in canvas units round its boss (VAR_BOSS) ---

def varangian_rings():
    return ring(435, 395) + ring(300, 258) + ring(195, 160)


def varangian_marks():
    ops = ring(195, 160)
    for k in range(16):
        a = math.radians(360 / 16 * k + 11.25)
        ops.append(bar((215 * math.cos(a), 215 * math.sin(a)), (320 * math.cos(a), 320 * math.sin(a)), 46))
    return ops


def varangian_petals():
    return ring(445, 415) + petals(8, 165, 385, 62)


def varangian_roundels():
    ops = []
    for deg in (-90, 30, 150):
        a = math.radians(deg)
        ops += ring(78, 42, 285 * math.cos(a), 285 * math.sin(a))
    return ops


def varangian_axe():
    """One axe lying level as on the seal, across the shield behind the boss: the head hanging below the haft at one
    end, the haft running on past it to a point (Mordtmann's description, Schlumberger 1884). The loop he describes at
    the grip's end is left off: at game size it made the axe read as a key."""
    return [bar((-395, 0), (300, 0), 52), circle(-395, 0, 34), poly([(290, -26), (405, 0), (290, 26)]),
            poly([(220, -34), (300, -34), (300, 34), (318, 100), (344, 198), (322, 238), (270, 258), (214, 248),
                  (168, 216), (200, 150), (234, 82), (238, 34), (220, 34)])]


def varangian_cross():
    return [rect(-75, -512, 75, 512), rect(-512, -75, 512, 75)]


def varangian_dragon():
    """A winged dragon across the shield, facing right, its body behind the boss as the raven's is now: our own simple
    drawing after the dragon standard, shrunk about the centre until it keeps inside the rim's paint limit."""
    spine = spline([(250, -215), (190, -160), (130, -90), (60, -20), (-40, 20), (-140, 40), (-230, 90), (-290, 170),
                    (-292, 256), (-226, 296)])
    knots = [70, 96, 140, 170, 170, 150, 110, 70, 40, 20]                   # its width at each point above
    widths = [knots[min(i // 12, 8)] + (knots[min(i // 12 + 1, 9)] - knots[min(i // 12, 8)]) * (i % 12) / 12
              for i in range(len(spine))]
    ops = [band(spine, widths),
           poly([(220, -262), (300, -272), (350, -240), (298, -226), (338, -196), (280, -186), (222, -202)]),
           poly([(228, -258), (205, -312), (256, -266)]),                                    # the head, its horn
           poly([(60, -80), (0, -250), (-120, -400), (-150, -300), (-250, -330), (-240, -232), (-330, -200),
                 (-260, -120), (-130, -40)]),                                                # the raised wing
           bar((110, 60), (150, 190), 62), bar((140, 192), (212, 202), 42),                  # the legs, their feet
           bar((-110, 80), (-140, 212), 66), bar((-150, 214), (-78, 222), 42)]
    s = 1.0
    while clearance(shift(ops, 0, 0, s))[1] > 425:
        s -= 0.01
    return shift(ops, 0, 0, s)


EMBLEMS = [  # (file, name, builder, "badge" or "field", rating on the sheet); the sheet lists the in-period ones first
    ("quartered", "Quartered", quartered, "field", "In period: 13th-c. icon"),
    ("scalloped_sun", "Scalloped sun", scalloped_sun, "badge", "In period: 13th-c. icon"),
    ("patriarchal_cross", "Double-barred cross", patriarchal_cross, "badge", "In period: coins 1212-1221"),
    ("calvary_cross", "Cross on steps", calvary_cross, "badge", "In period: coins 1212-1221"),
    ("greek_cross", "Greek cross", greek_cross, "badge", "In period: banners, crusader crosses"),
    ("ball_cross", "Ball-ended cross", ball_cross, "badge", "12th c.: Skylitzes banners"),
    ("rosette", "Rosette", rosette, "badge", "12th c.: a Guard shield, Skylitzes"),
    ("ic_xc_nika_cross", "IC XC NIKA cross", ic_xc_nika_cross, "badge", "12th c.: coins, Norman Sicily"),
    ("four_discs_cross", "Cross with four discs", four_discs_cross, "badge", "Earlier: 10th-c. flags"),
    ("flared_cross", "Flared cross", flared_cross, "badge", "Earlier: to c. 800, 11th c."),
    ("cross_crosslet", "Cross-crosslet on steps", cross_crosslet, "badge", "Earlier: c. 950-1092"),
    ("chi_rho", "Chi-Rho", chi_rho, "badge", "Earlier: 4th c."),
    ("iota_chi", "Iota-Chi", iota_chi, "badge", "Earlier: 4th c."),
    ("staurogram", "Staurogram", staurogram, "badge", "Earlier: 4th c."),
]

VARANGIAN = [  # (file or None for no emblem, name, builder, rating)
    ("varangian_rings", "Rings round the boss", varangian_rings, "Attested: Guard, Skylitzes"),
    ("varangian_marks", "Band of marks", varangian_marks, "Attested: Guard, Skylitzes"),
    ("varangian_petals", "Petal wheel", varangian_petals, "Attested: Guard, Skylitzes"),
    (None, "Plain, boss only", None, "Attested: Guard, Skylitzes"),
    ("varangian_roundels", "Three roundels", varangian_roundels, "Plausible: a Guard kite shield"),
    ("varangian_axe", "The Guard's axe", varangian_axe, "Plausible: interpreter's seal"),
    ("varangian_cross", "Cross to the rim", varangian_cross, "Plausible: English crosses 1188-1277"),
    ("varangian_dragon", "Dragon", varangian_dragon, "Weak: English standard, 1066"),
]


# --- the Icon Bearer's banner: a square field with three streamers (a bandon) ---

BANNER_W, BANNER_H = 1024, 512       # the square is the left 512 x 512


def banner_outline():
    return [rect(0, 0, 512, 512),
            poly([(505, 0), (1024, 34), (505, 150)]), poly([(505, 181), (980, 256), (505, 331)]),
            poly([(505, 362), (1024, 478), (505, 512)])]


BANNERS = [  # (emblem file or None, name, rating)
    ("four_discs_cross", "Cross with four discs", "Earlier: 10th-c. flags; the author's lean"),
    ("ball_cross", "Ball-ended cross", "12th c.: Skylitzes banners"),
    ("greek_cross", "Greek cross", "12th c.: Skylitzes banner"),
    (None, "Plain, streamers only", "12th c.: Skylitzes pennants"),
]


# --- the Icon Bearer's icons: bold shapes, a halo and blocks of colour, no fine faces ---

def spear(x0, y0, x1, y1):
    """A spear from its butt (x0, y0) up to a leaf-shaped head past (x1, y1)."""
    a = math.atan2(y1 - y0, x1 - x0)
    ux, uy, nx, ny = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    head = [(x1 - ux * 10 + nx * 22, y1 - uy * 10 + ny * 22), (x1 + ux * 95, y1 + uy * 95),
            (x1 - ux * 10 - nx * 22, y1 - uy * 10 - ny * 22), (x1 - ux * 40, y1 - uy * 40)]
    return [bar((x0, y0), (x1, y1), 30, PALE), poly(head, PALE)]


def bust(cloak, body=ARMOUR):
    """A saint's shoulders and chest: the body, a cloak over both shoulders."""
    return [poly([(-240, 380), (240, 380), (225, 80), (150, 10), (60, -25), (-60, -25), (-150, 10), (-225, 80)], body),
            poly([(-280, 380), (-205, 380), (-150, 60), (-60, -25), (-150, 5), (-235, 70), (-280, 150)], cloak),
            poly([(280, 380), (205, 380), (150, 60), (60, -25), (150, 5), (235, 70), (280, 150)], cloak)]


def beard(y, point, colour=HAIR):
    """A beard round the jaw of a face centred at y, the mouth left clear above it; pointed or rounded at the chin."""
    chin = [(-30, y + 124), (0, y + 148), (30, y + 124)] if point else [(-40, y + 116), (0, y + 128), (40, y + 116)]
    return poly([(-84, y + 20), (-80, y + 56), (-62, y + 94)] + chin + [(62, y + 94), (80, y + 56), (84, y + 20),
                 (60, y + 30), (32, y + 56), (-32, y + 56), (-60, y + 30)], colour)


def head(y=-150, hair=HAIR, hair_r=108, face_r=84, bearded=False, halo_r=165):
    ops = [circle(0, y - 20, halo_r, HALO), circle(0, y - 18, hair_r, hair), circle(0, y + 6, face_r, SKIN)]
    if bearded:
        ops.append(beard(y - 12, True, hair))
    return ops


def icon_current():
    """The panel as ib_common.build_icon paints it now: a red robe, a gold halo, a face."""
    return [poly([(-200, 360), (200, 360), (130, -40), (-130, -40)], ROBE), circle(0, -150, 170, HALO),
            circle(0, -140, 100, SKIN)]


def icon_pantokrator():
    ops = [poly([(-250, 380), (250, 380), (235, 90), (140, 10), (-140, 10), (-235, 90)], ROBE),
           poly([(40, 10), (140, 10), (235, 90), (250, 380), (-60, 380), (-190, 330), (-120, 250), (30, 140)],
                HIMATION),
           circle(0, -150, 170, HALO),
           rect(-26, -320, 26, -236, ROBE), rect(-170, -176, -96, -124, ROBE), rect(96, -176, 170, -124, ROBE),
           circle(0, -150, 112, HAIR), rect(-112, -160, -74, -40, HAIR), rect(74, -160, 112, -40, HAIR),
           circle(0, -135, 84, SKIN), beard(-147, False),
           rect(80, 120, 240, 330, HALO), rect(112, 152, 208, 298, ROBE), circle(-95, 150, 40, SKIN)]
    return ops


def icon_hodegetria():
    return [circle(-40, -170, 172, HALO),
            poly([(-280, 380), (280, 380), (270, 90), (150, -20), (70, -50), (-120, -60), (-230, 20), (-280, 140)],
                 ROBE),
            circle(-40, -150, 148, ROBE), circle(-40, -140, 76, SKIN),
            circle(128, -10, 90, HALO), poly([(55, 50), (205, 35), (240, 200), (70, 215)], CHILD),
            circle(128, -2, 46, SKIN), circle(-70, 130, 40, SKIN)]


def icon_nikopoios():
    return [circle(0, -190, 170, HALO),
            poly([(-280, 380), (280, 380), (270, 90), (170, -40), (-170, -40), (-270, 90)], ROBE),
            circle(0, -178, 146, ROBE), circle(0, -170, 74, SKIN),
            circle(0, 45, 92, HALO), poly([(-92, 95), (92, 95), (108, 265), (-108, 265)], CHILD),
            circle(0, 52, 46, SKIN), circle(-128, 175, 40, SKIN), circle(128, 175, 40, SKIN)]


def icon_george():
    return (bust(ROBE) + head() + spear(-175, 380, -150, -330) + [circle(-162, 150, 38, SKIN)]
            + [circle(178, 250, 100, HALO), circle(178, 250, 70, ROBE)])


def icon_demetrios():
    return (bust(ROBE) + head() + [bar((-190, 380), (-190, -300), 30, PALE),
                                   poly([(-190, -345), (-40, -345), (-70, -300), (-40, -255), (-190, -255)], HALO),
                                   poly([(-178, -333), (-72, -333), (-92, -300), (-72, -267), (-178, -267)], ROBE),
                                   circle(-190, 140, 38, SKIN)]
            + [ellipse(178, 245, 92, 128, HALO), ellipse(178, 245, 64, 100, ROBE)])


def icon_theodore():
    return (bust(ROBE) + head(bearded=True, hair_r=118) + spear(175, 380, 150, -330) + [circle(162, 150, 38, SKIN)]
            + [ellipse(-178, 245, 92, 128, HALO), ellipse(-178, 245, 64, 100, ROBE)])


def icon_michael():
    wing = [(-40, -10), (-150, -250), (-265, -370), (-280, -120), (-250, 90), (-150, 120)]
    return ([poly(wing, WING), poly([(-x, y) for x, y in wing], WING)]
            + [poly([(-205, 380), (205, 380), (190, 80), (110, 0), (-110, 0), (-190, 80)], ROBE),
               rect(-32, 0, 32, 380, HALO)]
            + head(hair_r=104) + [bar((178, 380), (160, -250), 30, PALE), circle(160, -262, 30, PALE),
                                  circle(-150, 170, 58, PALE), circle(-150, 170, 30, HALO)])


ICONS = [  # (file, name, builder, rating)
    ("icon_current", "The panel now", icon_current, "ib_common.build_icon"),
    ("icon_hodegetria", "Virgin Hodegetria", icon_hodegetria, "Prized: kept under Latin rule 1204-1261"),
    ("icon_nikopoios", "Virgin and Child, frontal", icon_nikopoios, "In period: coins 1185-1195"),
    ("icon_pantokrator", "Christ Pantokrator", icon_pantokrator, "In period: coins to 1254/5"),
    ("icon_george", "St George", icon_george, "In period: Komnenian seals, icons"),
    ("icon_demetrios", "St Demetrios", icon_demetrios, "In period: Komnenian seals"),
    ("icon_theodore", "St Theodore", icon_theodore, "Near: 10th-11th c.; 14th-c. banner"),
    ("icon_michael", "St Michael", icon_michael, "In period: coins 1185-1195"),
]


# --- placing, drawing and writing ---

def place(ops, mode):
    """The emblem in canvas pixels (0..SIZE, y down): a badge centred and fitted inside FIT, a field as drawn."""
    if mode == "field":
        s, ox, oy = 1.0, 0.0, 0.0
    else:
        xs, ys, far = [], [], []
        for kind, geo, cut in ops:
            if cut:
                continue
            if kind == "poly":
                xs += [x for x, _ in geo]
                ys += [y for _, y in geo]
            else:
                cx, cy, r = geo
                xs += [cx - r, cx + r]
                ys += [cy - r, cy + r]
        ox, oy = -(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2
        for kind, geo, cut in ops:
            if cut:
                continue
            if kind == "poly":
                far += [math.hypot(x + ox, y + oy) for x, y in geo]
            else:
                cx, cy, r = geo
                far.append(math.hypot(cx + ox, cy + oy) + r)
        s = FIT / max(far)
    return shift(ops, SIZE / 2, SIZE / 2, s, ox, oy)


def shift(ops, cx, cy, s=1.0, ox=0.0, oy=0.0):
    out = []
    for kind, geo, c in ops:
        if kind == "poly":
            out.append((kind, [(cx + s * (x + ox), cy + s * (y + oy)) for x, y in geo], c))
        else:
            x, y, r = geo
            out.append((kind, (cx + s * (x + ox), cy + s * (y + oy), s * r), c))
    return out


def shapes(ops):
    """An emblem's ops grouped into shapes: each fill with the cuts that follow it (its holes)."""
    out = []
    for op in ops:
        if op[2] is True:
            out[-1].append(op)
        else:
            out.append([op])
    return out


def _draw(d, kind, geo, fill):
    if kind == "poly":
        d.polygon([(x * SS, y * SS) for x, y in geo], fill=fill)
    else:
        cx, cy, r = geo
        d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill)


def render(ops, w=SIZE, h=SIZE):
    """An emblem as a white-on-transparent RGBA image, antialiased by supersampling."""
    full = Image.new("L", (w * SS, h * SS), 0)
    for group in shapes(ops):
        layer = Image.new("L", full.size, 0)
        d = ImageDraw.Draw(layer)
        for kind, geo, cut in group:
            _draw(d, kind, geo, 0 if cut else 255)
        full = ImageChops.lighter(full, layer)
    img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    img.putalpha(full.resize((w, h), Image.BOX))
    return img


def paint(ops, background, w=ICON_W, h=ICON_H):
    """An icon: its shapes painted in order over the background, antialiased by supersampling."""
    big = Image.new("RGB", (w * SS, h * SS), background)
    d = ImageDraw.Draw(big)
    for kind, geo, colour in ops:
        _draw(d, kind, geo, colour)
    return big.resize((w, h), Image.BOX)


def _subpath(kind, geo):
    if kind == "poly":
        return "M" + " L".join("%.1f %.1f" % p for p in geo) + " Z"
    cx, cy, r = geo
    return "M%.1f %.1f A%.1f %.1f 0 1 0 %.1f %.1f A%.1f %.1f 0 1 0 %.1f %.1f Z" % (
        cx + r, cy, r, r, cx - r, cy, r, r, cx + r, cy)


def svg(ops, title, w=SIZE, h=SIZE, background=None):
    """The same drawing as an SVG: an emblem as white paths (holes as even-odd subpaths), an icon as coloured ones."""
    if background is None:
        body = ['<path fill="#fff" fill-rule="evenodd" d="%s"/>' % " ".join(_subpath(k, g) for k, g, _ in group)
                for group in shapes(ops)]
    else:
        body = ['<rect width="%d" height="%d" fill="#%02x%02x%02x"/>' % ((w, h) + background)]
        body += ['<path fill="#%02x%02x%02x" d="%s"/>' % (c + (_subpath(k, g),)) for k, g, c in ops]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n' % (w, h, w, h)
            + "<title>%s</title>\n" % title + "\n".join(body) + "\n</svg>\n")


# --- the contact sheet ---

def field_rgb(team):
    """The team colour on a neutral face as the game's shader tints it: base x ((1 - m) + m x team)."""
    base = _srgb(TEAM_BASE)
    return tuple(round(255 * base * ((1 - TEAM_STRENGTH) + TEAM_STRENGTH * t)) for t in PALETTE[team])


def swatch(alpha, team, px, boss=False):
    """The emblem in gold on a round field px across (drawn 4x larger, then scaled down); with the Varangian's iron
    rim and boss if `boss`."""
    big = px * 4
    field = Image.new("L", (big, big), 0)
    ImageDraw.Draw(field).ellipse([0, 0, big - 1, big - 1], fill=255)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    img.paste(field_rgb(team) + (255,), mask=field)
    if alpha is not None:
        img.paste(GOLD + (255,), mask=ImageChops.multiply(alpha.resize((big, big), Image.LANCZOS), field))
    if boss:
        rim = big * 2 * VAR_RIM / SIZE
        out = Image.new("RGBA", (round(rim), round(rim)), (0, 0, 0, 0))
        d = ImageDraw.Draw(out)
        d.ellipse([0, 0, out.width - 1, out.height - 1], fill=IRON + (255,))
        off = (out.width - big) // 2
        out.alpha_composite(img, (off, off))
        b = big * VAR_BOSS / SIZE
        c = out.width / 2
        d.ellipse([c - b, c - b, c + b, c + b], fill=IRON + (255,))
        img = out
    return img.resize((px, px), Image.LANCZOS)


def banner_swatch(alpha, team, square):
    """The banner in the team colour on a short pole, the emblem in gold in its square (`square` px)."""
    k = 4
    w, h = square * 2 * k, square * k
    shape = render(shift(banner_outline(), 0, 0, w / BANNER_W), w, h).getchannel("A")
    img = Image.new("RGBA", (w + 6 * k, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle([0, 0, 5 * k, h - 1], fill=(92, 58, 30, 255))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(field_rgb(team) + (255,), mask=shape)
    if alpha is not None:
        em = Image.new("L", (w, h), 0)
        em.paste(alpha.resize((h, h), Image.LANCZOS), (0, 0))
        layer.paste(GOLD + (255,), mask=em)
    img.alpha_composite(layer, (6 * k, 0))
    return img.resize((img.width // k, img.height // k), Image.LANCZOS)


def panel(icon, px_per_m):
    """The icon in its gold frame as on the pole: the panel 0.34 x 0.44 m at px_per_m."""
    w, h, b = round(0.34 * px_per_m), round(0.44 * px_per_m), 0.03 * px_per_m
    img = Image.new("RGB", (w, h), HALO)
    inner = icon.resize((max(1, round(w - 2 * b)), max(1, round(h - 2 * b))), Image.LANCZOS)
    img.paste(inner, (round(b), round(b)))
    return img


def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/%s.ttf" % ("arialbd" if bold else "arial"), size)


def raven_now():
    """The Varangian's shield as it is now, cut from its committed gear review (the raven on dark red)."""
    im = Image.open(REPO / "art" / "varangian" / "review" / "sword_shield_gear_old_new_sheet.png").convert("RGBA")
    # (the new shield's face, boss side, in the review's "props alone" panel)
    crop = im.crop((522, 268, 728, 474))
    mask = Image.new("L", crop.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, crop.width - 1, crop.height - 1], fill=255)
    crop.putalpha(mask)
    return crop


INK, GREY, PAPER = (40, 36, 30), (110, 104, 96), (232, 228, 220)
COLS, CW, MARGIN = 4, 460, 20


def card_label(d, x, y, number, name, key, rating):
    d.text((x + 20, y), "%s. %s" % (number, name), fill=INK, font=font(20, True))
    d.text((x + 20, y + 26), rating, fill=GREY, font=font(15))
    if key:
        d.text((x + 20, y + 46), key + ".png", fill=GREY, font=font(13))


SHEETS = [  # (file, title, the sections on it); each section is drawn by its card below
    ("contact_sheet.png", "Shield emblems for 1181-1308", ["Shields"]),
    ("contact_sheet_icon_bearer.png", "The Icon Bearer's banners and icons for 1181-1308",
     ["Icon Bearer: banners", "Icon Bearer: icons"]),
    ("contact_sheet_varangian.png", "The Varangian's round shield: emblems for 1181-1308", ["Varangian"]),
]


def draw_card(sheet, d, section, i, item, x, cy):
    """One design's card: its swatches at the top, its name, rating and file below."""
    if section == "Shields":
        key, label, alpha, rating = item
        for j, team in enumerate(("red", "blue")):
            sheet.alpha_composite(swatch(alpha, team, BIG_PX), (x + 20 + j * 220, cy + 10))
            small = swatch(alpha, team, GAME_PX)
            sheet.alpha_composite(small, (x + 20 + j * 45, cy + 235 + (ZOOM * GAME_PX - GAME_PX) // 2))
            zoom = small.resize((GAME_PX * ZOOM, GAME_PX * ZOOM), Image.NEAREST)
            sheet.alpha_composite(zoom, (x + 125 + j * (GAME_PX * ZOOM + 15), cy + 235))
        card_label(d, x, cy + 362, i + 1, label, key, rating)
    elif section.endswith("banners"):
        key, label, rating = item
        alpha = emblems_alpha.get(key)
        for j, team in enumerate(("red", "blue")):
            sheet.alpha_composite(banner_swatch(alpha, team, 104), (x + 12 + j * 222, cy + 10))
            small = banner_swatch(alpha, team, 29)
            sheet.alpha_composite(small, (x + 20, cy + 140 + j * 44))
            sheet.alpha_composite(small.resize((small.width * 2, small.height * 2), Image.NEAREST),
                                  (x + 105 + j * 150, cy + 142))
        card_label(d, x, cy + 250, i + 1, label, key, rating)
    elif section.endswith("icons"):
        key, label, icon, rating = item
        sheet.paste(panel(icon, 500), (x + 20, cy + 10))
        small = panel(icon, 57.37)
        sheet.paste(small, (x + 215, cy + 10 + (100 - small.height) // 2))
        sheet.paste(small.resize((small.width * 4, small.height * 4), Image.NEAREST), (x + 260, cy + 10))
        card_label(d, x, cy + 245, i + 1, label, key, rating)
    elif item[0] == "raven":
        now = raven_now()
        sheet.alpha_composite(now.resize((BIG_PX, BIG_PX), Image.LANCZOS), (x + 20, cy + 10))
        small = now.resize((VAR_PX, VAR_PX), Image.LANCZOS)
        sheet.alpha_composite(small, (x + 20, cy + 235 + (3 * VAR_PX - VAR_PX) // 2))
        sheet.alpha_composite(small.resize((VAR_PX * 3, VAR_PX * 3), Image.NEAREST), (x + 80, cy + 235))
        d.text((x + 240, cy + 40), "The raven on its\ndark red field, as\nthe downloaded\nshield has it now.",
               fill=GREY, font=font(15))
        card_label(d, x, cy + 382, "Now", "Raven (current)", None, "attested 878-1066, war banner only")
    else:
        key, label, alpha, rating = item
        for j, team in enumerate(("red", "blue")):
            sheet.alpha_composite(swatch(alpha, team, BIG_PX, boss=True), (x + 20 + j * 220, cy + 10))
            small = swatch(alpha, team, VAR_PX, boss=True)
            sheet.alpha_composite(small, (x + 20 + j * 55, cy + 235 + (3 * VAR_PX - VAR_PX) // 2))
            sheet.alpha_composite(small.resize((VAR_PX * 3, VAR_PX * 3), Image.NEAREST),
                                  (x + 130 + j * (VAR_PX * 3 + 12), cy + 235))
        card_label(d, x, cy + 382, "V%d" % i, label, key, rating)


def contact_sheets(emblems, varangian, icons, out):
    """The three sheets in SHEETS: shields, the Icon Bearer, the Varangian."""
    sections = {"Shields": ("Gold on the game's red and blue team tints, in-period designs first. Top: %d px across. "
                            "Below: game size, %d px, and the same image at %dx." % (BIG_PX, GAME_PX, ZOOM),
                            emblems, 430),
                "Icon Bearer: banners": ("A bandon (a square with streamers) in the team colour, the emblem in gold. "
                                         "Below: game size for a 0.5 m square, 29 px, and the same image at 2x.",
                                         BANNERS, 330),
                "Icon Bearer: icons": ("The panel in its gold frame: large, at game size (0.34 x 0.44 m, "
                                       "20 x 25 px) and that at 4x. Colours of ib_common.build_icon.", icons, 330),
                "Varangian": ("Round shield: the current raven, then the candidates in gold on the team tints round "
                              "the iron boss and rim, at %d px across, at game size (%d px, 0.81 m) and that at 3x."
                              % (BIG_PX, VAR_PX), [("raven",)] + list(varangian), 450)}
    for file, title, names in SHEETS:
        head = 118
        height = head + sum(70 + (len(sections[n][1]) + COLS - 1) // COLS * sections[n][2] for n in names) + MARGIN
        sheet = Image.new("RGBA", (COLS * CW + 2 * MARGIN, height), PAPER + (255,))
        d = ImageDraw.Draw(sheet)
        d.text((MARGIN + 20, 18), title, fill=INK, font=font(30, True))
        d.text((MARGIN + 20, 60), "Every design is our own drawing. Each carries its evidence for 1181-1308; sources, "
               "dates and ratings are in README.md in this folder.", fill=GREY, font=font(18))
        y = head
        for name in names:
            sub, cards, ch = sections[name]
            d.line([(MARGIN + 20, y + 4), (sheet.width - MARGIN - 20, y + 4)], fill=GREY, width=2)
            d.text((MARGIN + 20, y + 12), name, fill=INK, font=font(26, True))
            d.text((MARGIN + 20, y + 44), sub, fill=GREY, font=font(16))
            y += 70
            for i, item in enumerate(cards):
                draw_card(sheet, d, name, i, item, MARGIN + (i % COLS) * CW, y + (i // COLS) * ch)
            y += (len(cards) + COLS - 1) // COLS * ch
        sheet.convert("RGB").save(out / file, optimize=True)


emblems_alpha = {}


def clearance(ops):
    """A field emblem's nearest and farthest painted points from the centre (canvas units): the Varangian's designs
    keep outside the boss (VAR_BOSS) and inside the rim's paint limit (FIT, a little over for rings)."""
    near, far = [], []
    for kind, geo, cut in ops:
        if cut:
            continue
        if kind == "poly":
            d = [math.hypot(x, y) for x, y in geo]
            near.append(min(d))
            far.append(max(d))
        else:
            x, y, r = geo
            near.append(max(0.0, math.hypot(x, y) - r))
            far.append(math.hypot(x, y) + r)
    return min(near), max(far)


def main():
    global REPO
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE)
    ap.add_argument("--repo", type=Path, default=REPO, help="the repository (for the Varangian's current shield)")
    args = ap.parse_args()
    out, REPO = args.out, args.repo
    out.mkdir(parents=True, exist_ok=True)
    for key, _, build, _ in VARANGIAN:
        if build and key != "varangian_cross":
            near, far = clearance(build())
            print("%-20s paint from r %.0f to %.0f (boss %d, rim paint limit %d)" % (key, near, far, VAR_BOSS, FIT))

    def emblem(key, name, ops):
        img = render(ops)
        img.save(out / (key + ".png"), optimize=True)
        (out / (key + ".svg")).write_text(svg(ops, name), encoding="utf-8")
        emblems_alpha[key] = img.getchannel("A")
        return emblems_alpha[key]

    shields = [(key, name, emblem(key, name, place(build(), mode)), rating)
               for key, name, build, mode, rating in EMBLEMS]
    varangian = [(key, name, emblem(key, name, place(build(), "field")) if key else None, rating)
                 for key, name, build, rating in VARANGIAN]
    outline = shift(banner_outline(), 0, 0)
    render(outline, BANNER_W, BANNER_H).save(out / "banner_bandon.png", optimize=True)
    (out / "banner_bandon.svg").write_text(svg(outline, "Bandon", BANNER_W, BANNER_H), encoding="utf-8")
    icons = []
    for key, name, build, rating in ICONS:
        ops = shift(build(), ICON_W / 2, ICON_H / 2)
        img = paint(ops, FIELD)
        img.save(out / (key + ".png"), optimize=True)
        (out / (key + ".svg")).write_text(svg(ops, name, ICON_W, ICON_H, FIELD), encoding="utf-8")
        icons.append((key, name, img, rating))
    contact_sheets(shields, varangian, icons, out)
    print("wrote %d emblems, the banner, %d icons and the sheets %s" % (len(emblems_alpha), len(icons),
                                                                    ", ".join(str(out / f) for f, _, _ in SHEETS)))


if __name__ == "__main__":
    main()
