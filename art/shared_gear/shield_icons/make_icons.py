"""Byzantine shield emblems for the author to choose from (2026-09-27: "I had an idea for shield iconography, it might
be neat to have it vary a bit"). Each emblem is drawn here from simple geometry: no image is traced or copied, the
symbols themselves are public domain. For each one this writes, beside this script, a 1024 x 1024 PNG in one colour
(white) on transparent, since the shield's field is the team colour and the emblem is its only painted part, and the
same drawing as an SVG; then contact_sheet.png. Sources, dates and notes: README.md.

    py -3 art/shared_gear/shield_icons/make_icons.py [--out DIR]

Design space: y down, the canvas centre at (0, 0), the canvas edge at 512. A "badge" emblem is centred on its box and
scaled so its farthest point is FIT from the centre, inside a round shield's rim; a "field" emblem is drawn in canvas
units and fills the square, for the shield's outline to clip. A cut makes a hole in the shape drawn just before it.
"""

import argparse
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SIZE, SS = 1024, 4                   # the PNG's size (px); supersampling
FIT = 440                            # a badge's farthest point from the centre (the canvas edge is 512)

# The contact sheet: gold on the game's red and blue team tints (palettes 1 and 2, runtime/preview/tools/
# preview_hoplite_team_colour.py) over the neutral albedo at the team mask's strength (art/vanguard/gear/
# prepare_kite_shield.py), in sRGB.
GOLD = (206, 170, 80)
PALETTE = {"red": (0.800, 0.109, 0.219), "blue": (0.058, 0.572, 0.831)}
TEAM_BASE, TEAM_STRENGTH = 0.67, 0.76
GAME_PX, BIG_PX, ZOOM = 30, 200, 4   # swatches: game size (a 0.5 m shield at 57.37 px/m is 29 px), large; the zoom


# --- drawing primitives: ("poly", points, cut) and ("circle", (cx, cy, r), cut) ---

def poly(pts, cut=False):
    return ("poly", [(float(x), float(y)) for x, y in pts], cut)


def circle(cx, cy, r, cut=False):
    return ("circle", (float(cx), float(cy), float(r)), cut)


def rect(x0, y0, x1, y1, cut=False):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], cut)


def bar(p, q, w):
    """A straight stroke w wide from p to q, its ends square across it."""
    (x0, y0), (x1, y1) = p, q
    d = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / d * w / 2, (x1 - x0) / d * w / 2
    return poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])


def band(path, w):
    """A stroke w wide along a smooth open path."""
    left, right = [], []
    for i, (x, y) in enumerate(path):
        (ax, ay), (bx, by) = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        d = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / d * w / 2, (bx - ax) / d * w / 2
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return poly(left + right[::-1])


def slant(xt, xb, y0, y1, sh):
    """A slanting stroke with level ends: its top edge from xt to xt + sh at y0, its bottom from xb to xb + sh at y1."""
    return poly([(xt, y0), (xt + sh, y0), (xb + sh, y1), (xb, y1)])


def arc(cx, cy, rx, ry, a0, a1, n=96):
    """Points on an ellipse from angle a0 to a1 (degrees; y down, so 90 is straight down)."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def radial(fn, n=1440):
    """A closed outline r = fn(theta) round the centre."""
    return [(fn(t) * math.cos(t), fn(t) * math.sin(t)) for t in (2 * math.pi * k / n for k in range(n))]


def rotate(pts, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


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


# --- the emblems ---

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
    ops = [circle(0, 0, 455), circle(0, 0, 383, cut=True)]
    for deg in (90, 30, 150):
        dx, dy = 400 * math.cos(math.radians(deg)), 400 * math.sin(math.radians(deg))
        ops.append(bar((-dx, -dy), (dx, dy), 92))
    return ops


def staurogram():
    w = 96
    return [rect(-w / 2, -446, w / 2, 440), rect(-270, -50 - w / 2, 270, -50 + w / 2),
            band(arc(0, -300, 140, 100, -90, 90), 92)]


def rosette():
    ops = [circle(0, 0, 445), circle(0, 0, 382, cut=True)]
    r0, r1, half = 60, 335, 54
    upper = [(r0 + (r1 - r0) * u, half * math.sin(math.pi * u) ** 0.85) for u in (k / 48 for k in range(49))]
    petal = upper + [(x, -y) for x, y in reversed(upper[1:-1])]
    ops += [poly(rotate(petal, 45 * k - 90)) for k in range(8)]
    return ops + [circle(0, 0, 88), circle(0, 0, 30, cut=True)]


def scalloped_sun():
    outer = radial(lambda t: 392 + 48 * abs(math.sin(12 * t)) ** 0.5)
    inner = radial(lambda t: 150 + 62 * abs(math.cos(2 * t)) ** 0.5)
    return [poly(outer), poly(inner, cut=True), circle(0, 0, 64)]


def quartered():
    return [rect(-512, -512, 0, 0), rect(0, 0, 512, 512)]


EMBLEMS = [  # (file, name on the sheet, builder, "badge" or "field")
    ("greek_cross", "Greek cross", greek_cross, "badge"),
    ("flared_cross", "Flared cross", flared_cross, "badge"),
    ("ball_cross", "Ball-ended cross", ball_cross, "badge"),
    ("four_discs_cross", "Cross with four discs", four_discs_cross, "badge"),
    ("ic_xc_nika_cross", "IC XC NIKA cross", ic_xc_nika_cross, "badge"),
    ("calvary_cross", "Cross on steps", calvary_cross, "badge"),
    ("patriarchal_cross", "Double-barred cross", patriarchal_cross, "badge"),
    ("cross_crosslet", "Cross-crosslet on steps", cross_crosslet, "badge"),
    ("chi_rho", "Chi-Rho", chi_rho, "badge"),
    ("iota_chi", "Iota-Chi", iota_chi, "badge"),
    ("staurogram", "Staurogram", staurogram, "badge"),
    ("rosette", "Rosette", rosette, "badge"),
    ("scalloped_sun", "Scalloped sun", scalloped_sun, "badge"),
    ("quartered", "Quartered", quartered, "field"),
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
    c = SIZE / 2
    out = []
    for kind, geo, cut in ops:
        if kind == "poly":
            out.append((kind, [(c + s * (x + ox), c + s * (y + oy)) for x, y in geo], cut))
        else:
            cx, cy, r = geo
            out.append((kind, (c + s * (cx + ox), c + s * (cy + oy), s * r), cut))
    return out


def shapes(ops):
    """The ops grouped into shapes: each fill with the cuts that follow it (its holes)."""
    out = []
    for op in ops:
        if op[2]:
            out[-1].append(op)
        else:
            out.append([op])
    return out


def render(ops):
    """The emblem as a white-on-transparent RGBA image, SIZE square, antialiased by supersampling."""
    full = Image.new("L", (SIZE * SS, SIZE * SS), 0)
    for group in shapes(ops):
        layer = Image.new("L", full.size, 0)
        d = ImageDraw.Draw(layer)
        for kind, geo, cut in group:
            v = 0 if cut else 255
            if kind == "poly":
                d.polygon([(x * SS, y * SS) for x, y in geo], fill=v)
            else:
                cx, cy, r = geo
                d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=v)
        full = ImageChops.lighter(full, layer)
    img = Image.new("RGBA", (SIZE, SIZE), (255, 255, 255, 0))
    img.putalpha(full.resize((SIZE, SIZE), Image.BOX))
    return img


def _subpath(kind, geo):
    if kind == "poly":
        return "M" + " L".join("%.1f %.1f" % p for p in geo) + " Z"
    cx, cy, r = geo
    return "M%.1f %.1f A%.1f %.1f 0 1 0 %.1f %.1f A%.1f %.1f 0 1 0 %.1f %.1f Z" % (
        cx + r, cy, r, r, cx - r, cy, r, r, cx + r, cy)


def svg(ops, title):
    """The same drawing as an SVG: one white path per shape, its holes as even-odd subpaths."""
    body = ['<path fill="#fff" fill-rule="evenodd" d="%s"/>' % " ".join(_subpath(k, g) for k, g, _ in group)
            for group in shapes(ops)]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n' % ((SIZE,) * 4)
            + "<title>%s</title>\n" % title + "\n".join(body) + "\n</svg>\n")


# --- the contact sheet ---

def _srgb(c):
    return 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c


def field_rgb(team):
    """The team colour on the shield's neutral face as the game's shader tints it: base x ((1 - m) + m x team)."""
    base = _srgb(TEAM_BASE)
    return tuple(round(255 * base * ((1 - TEAM_STRENGTH) + TEAM_STRENGTH * t)) for t in PALETTE[team])


def swatch(alpha, team, px):
    """The emblem in gold on a round field px across (drawn 4x larger, then scaled down)."""
    big = px * 4
    field = Image.new("L", (big, big), 0)
    ImageDraw.Draw(field).ellipse([0, 0, big - 1, big - 1], fill=255)
    emblem = ImageChops.multiply(alpha.resize((big, big), Image.LANCZOS), field)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    img.paste(field_rgb(team) + (255,), mask=field)
    img.paste(GOLD + (255,), mask=emblem)
    return img.resize((px, px), Image.LANCZOS)


def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/%s.ttf" % ("arialbd" if bold else "arial"), size)


def contact_sheet(items, path):
    cols, cw, ch, margin, head = 4, 460, 400, 20, 118
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cw + 2 * margin, head + rows * ch + margin), (232, 228, 220, 255))
    d = ImageDraw.Draw(sheet)
    ink, grey = (40, 36, 30), (110, 104, 96)
    d.text((margin + 20, 18), "Byzantine shield emblems: candidates for 1181-1308", fill=ink, font=font(30, True))
    d.text((margin + 20, 60), "Gold on the game's red and blue team tints. Top: %d px across. Below: game size, %d px "
           "(left), and the same %d px image at %dx (right)." % (BIG_PX, GAME_PX, GAME_PX, ZOOM), fill=grey, font=font(18))
    d.text((margin + 20, 84), "Sources, dates and notes: README.md in this folder.", fill=grey, font=font(18))
    for i, (key, name, alpha) in enumerate(items):
        x, y = margin + (i % cols) * cw, head + (i // cols) * ch
        for j, team in enumerate(("red", "blue")):
            img = swatch(alpha, team, BIG_PX)
            sheet.alpha_composite(img, (x + 20 + j * 220, y + 10))
            small = swatch(alpha, team, GAME_PX)
            sheet.alpha_composite(small, (x + 20 + j * 45, y + 235 + (ZOOM * GAME_PX - GAME_PX) // 2))
            zoom = small.resize((GAME_PX * ZOOM, GAME_PX * ZOOM), Image.NEAREST)
            sheet.alpha_composite(zoom, (x + 125 + j * (GAME_PX * ZOOM + 15), y + 235))
        d.text((x + 20, y + 360), "%d. %s" % (i + 1, name), fill=ink, font=font(20, True))
        d.text((x + 290, y + 364), key + ".png", fill=grey, font=font(14))
    sheet.convert("RGB").save(path, optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE)
    out = ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    items = []
    for key, name, build, mode in EMBLEMS:
        ops = place(build(), mode)
        img = render(ops)
        img.save(out / (key + ".png"), optimize=True)
        (out / (key + ".svg")).write_text(svg(ops, name), encoding="utf-8")
        items.append((key, name, img.getchannel("A")))
        print("%-20s %s" % (key, mode))
    contact_sheet(items, out / "contact_sheet.png")
    print("contact sheet:", out / "contact_sheet.png")


if __name__ == "__main__":
    main()
