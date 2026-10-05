"""The game's team tint for R43: one neutral value per armor/cloth constant, times each player palette.

The SHCDE TeamColour shader multiplies a sprite pixel by (1 - m) + m x palette (sRGB). Each R42 colour
constant c gets one neutral sRGB grey s, solved so the RED team (palette 1) keeps c's linear luminance,
i.e. the approved darker ruddy depth. Every other team reuses the same s, as one sprite does in game.
Palettes: runtime/preview/tools/preview_hoplite_team_colour.py (installed spriteLoader.defaultColours).
"""

STRENGTH = 0.76  # team mask strength used by the mod's other team cloth (Border Rider, Cataphract)
ARMOR_STRENGTH, ARMOR_DEPTH = 0.50, 0.70  # R44: armour mask strength; red-team luminance vs darker ruddy
PALETTES = {  # index: (name, sRGB 0-1); 0 and 9 are not player colours
    1: ('Red', (0.800, 0.109, 0.219)),
    2: ('Blue', (0.058, 0.572, 0.831)),
    3: ('Orange', (0.945, 0.478, 0.121)),
    4: ('Yellow', (1.000, 0.823, 0.137)),
    5: ('Purple', (0.654, 0.156, 0.764)),
    6: ('Grey', (0.435, 0.435, 0.435)),
    7: ('Light blue', (0.274, 0.992, 0.984)),
    8: ('Green', (0.301, 0.831, 0.129)),
}


def linear(v):
    return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92


def srgb(v):
    return 1.055 * v ** (1 / 2.4) - 0.055 if v > 0.0031308 else v * 12.92


def lum(rgb):
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def tint(index, m=STRENGTH):
    return tuple((1 - m) + m * t for t in PALETTES[index][1])


def apply(s, index, m=STRENGTH):
    """Linear RGB of neutral sRGB grey s under palette `index` at mask strength m."""
    return tuple(linear(min(1.0, s * t)) for t in tint(index, m))


def neutral_for(c, m=STRENGTH, depth=1.0):
    """Neutral sRGB grey whose red-team result has `depth` x the linear luminance of constant c."""
    target, lo, hi = lum(c) * depth, 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lum(apply(mid, 1, m)) < target else (lo, mid)
    return (lo + hi) / 2
