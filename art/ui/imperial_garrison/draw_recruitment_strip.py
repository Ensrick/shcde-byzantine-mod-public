"""Draw an original Imperial Garrison recruitment-strip concept.

The output is a self-contained, transparent 1124 x 390 RGBA image.  All
architecture and surface texture is generated here; no game artwork is read or
embedded.  The eight equal bays follow the Bedouin panel's 140 px pitch.
"""

from __future__ import annotations

from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter


W, H = 1124, 390
PITCH = 140
HERE = Path(__file__).resolve().parent
OUT = HERE / "imperial_garrison_recruitment_strip.png"
REVIEW = HERE / "recruitment_strip_800x195_review.png"
SEED = 0xB1A35


def rgb(hex_value: str) -> tuple[int, int, int]:
    return tuple(bytes.fromhex(hex_value.strip("#")))  # type: ignore[return-value]


def arch_shape(cx: float, rx: float, top: float, shoulder: float, foot: float):
    """Two shallow curves meet in a pointed crown like the Barracks bays."""
    p = [(cx - rx, foot), (cx - rx, shoulder)]
    left = []
    control_y = top + 29
    for i in range(25):
        t = i / 24
        x = cx - rx + rx * t * t
        y = (1 - t) ** 2 * shoulder + 2 * (1 - t) * t * control_y + t * t * top
        left.append((x, y))
    p += left
    p += [(2 * cx - x, y) for x, y in reversed(left[:-1])]
    p += [(cx + rx, foot)]
    return p


def texture(
    size: tuple[int, int], base: tuple[int, int, int], seed: int,
    low: int = 12, grain: int = 6,
) -> Image.Image:
    """Muted stone with soft patches and hand-cut grain."""
    rng = Random(seed)
    width, height = size
    coarse = Image.new("L", (max(2, width // 24), max(2, height // 20)))
    coarse.putdata([rng.randrange(76, 180) for _ in range(coarse.width * coarse.height)])
    coarse = coarse.resize(size, Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    cp = coarse.load()
    im = Image.new("RGBA", size)
    pixels = im.load()
    for y in range(height):
        for x in range(width):
            n = ((cp[x, y] - 128) * low // 52) + rng.randrange(-grain, grain + 1)
            # A faint warm/cool mineral variation keeps the light stone neutral.
            b = rng.randrange(-2, 3)
            pixels[x, y] = (
                max(0, min(255, base[0] + n + b)),
                max(0, min(255, base[1] + n)),
                max(0, min(255, base[2] + n - b)),
                255,
            )
    return im


def clipped_texture(
    target: Image.Image, mask: Image.Image, base: tuple[int, int, int],
    seed: int, low: int = 12, grain: int = 6,
) -> None:
    target.paste(texture((W, H), base, seed, low, grain), (0, 0), mask)


def line(draw: ImageDraw.ImageDraw, xy, fill, width=1):
    draw.line(xy, fill=fill, width=width, joint="curve")


def make() -> None:
    rng = Random(SEED)
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(image, "RGBA")

    # A cropped castle wall, with transparent crenel gaps in the top 39 px.
    wall_mask = Image.new("L", (W, H), 0)
    wm = ImageDraw.Draw(wall_mask)
    wm.rectangle((0, 38, W - 1, H - 1), fill=255)
    for x in range(-17, W + 30, 41):
        height = 7 if (x // 41) % 5 else 13
        wm.polygon([(x, 38), (x, height + 3), (x + 3, height),
                    (x + 24, height), (x + 28, height + 4), (x + 28, 38)], fill=255)
    clipped_texture(image, wall_mask, rgb("bdbba9"), SEED + 1, 12, 7)
    d = ImageDraw.Draw(image, "RGBA")

    # Irregular ashlar joints only where the masonry will remain visible.
    for y in (39, 52, 83, 112, 145, 178, 211, 243, 275, 321, 363):
        line(d, (0, y, W - 1, y), (73, 72, 61, 82), 1)
        line(d, (0, y + 1, W - 1, y + 1), (232, 227, 203, 66), 1)
        stride = 48 if y < 112 else 60
        shift = (y * 7) % stride
        for x in range(shift, W, stride):
            length = 13 if y < 112 else 31
            line(d, (x, y, x + rng.randrange(-2, 3), min(H - 1, y + length)),
                 (71, 69, 56, 64), 1)

    # Crenel faces: bevel and occasional chipped stone, subdued at display size.
    for x in range(-17, W + 30, 41):
        top = 7 if (x // 41) % 5 else 13
        line(d, (x + 2, top + 1, x + 24, top + 1), (235, 232, 211, 120), 2)
        line(d, (x + 27, top + 4, x + 27, 38), (80, 79, 68, 125), 2)
        line(d, (x + 1, 38, x + 26, 38), (71, 69, 56, 90), 1)
        for _ in range(15):
            sx = x + rng.randrange(2, 26)
            sy = rng.randrange(top + 3, 37)
            d.point((sx, sy), fill=(75, 71, 58, rng.randrange(40, 95)))
        line(d, (x + 5, top + 14, x + 12, top + 14), (77, 73, 62, 60), 1)
    d.rectangle((0, 43, W - 1, 47), fill=(220, 213, 188, 255))
    line(d, (0, 48, W - 1, 48), (76, 72, 60, 210), 2)
    line(d, (0, 51, W - 1, 51), (235, 230, 207, 175), 1)

    # Eight identical structural openings, each bounded by a narrow pier.
    for bay in range(8):
        left = bay * PITCH
        cx = left + PITCH / 2

        # Outer arch backing and a brick course. The ochre is close in value
        # to the Crusader Barracks wall, so the detail does not dominate.
        d.polygon(arch_shape(cx, 66, 51, 115, 282), fill=(87, 83, 69, 255))
        d.polygon(arch_shape(cx, 64, 53, 115, 280), fill=(155, 130, 108, 255))
        d.polygon(arch_shape(cx, 61, 55, 115, 279), fill=(210, 201, 177, 255))
        d.polygon(arch_shape(cx, 58, 58, 115, 279), fill=(101, 98, 82, 255))

        # Deep but pale alcove. A side vignette leaves the center open for a
        # future unit sprite without imposing an icon or other UI decoration.
        recess_mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(recess_mask).polygon(arch_shape(cx, 54, 63, 118, 280), fill=255)
        alcove = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cloud = Image.new("L", (7, 13))
        cloud.putdata([rng.randrange(68, 186) for _ in range(7 * 13)])
        cloud = cloud.resize((112, 219), Image.Resampling.BICUBIC).filter(
            ImageFilter.GaussianBlur(5)
        )
        cp = cloud.load()
        grain_cloud = Image.new("L", (28, 55))
        grain_cloud.putdata([rng.randrange(88, 168) for _ in range(28 * 55)])
        grain_cloud = grain_cloud.resize((112, 219), Image.Resampling.BICUBIC)
        gp = grain_cloud.load()
        ap = alcove.load()
        for y in range(62, 281):
            for x in range(max(0, int(cx - 55)), min(W, int(cx + 56))):
                edge = abs(x - cx) / 54
                top_shade = max(0.0, (139 - y) / 82)
                bottom_shade = max(0.0, (y - 258) / 22)
                shade = int(29 * edge ** 2 + 24 * top_shade + 24 * bottom_shade)
                cloud_value = cp[max(0, min(111, int(x - cx + 56))), y - 62]
                xx = max(0, min(111, int(x - cx + 56)))
                n = rng.randrange(-7, 8) + (cloud_value - 128) // 3 + (gp[xx, y - 62] - 128) // 5
                ap[x, y] = (max(0, 193 - shade + n),
                            max(0, 188 - shade + n),
                            max(0, 170 - shade + n), 255)
        image.paste(alcove, (0, 0), recess_mask)
        d = ImageDraw.Draw(image, "RGBA")
        for _ in range(60):
            mark_x = round(cx + rng.randrange(-49, 50))
            mark_y = rng.randrange(119, 271)
            length = rng.randrange(2, 9)
            mark_color = (93, 88, 74, rng.randrange(28, 63))
            line(d, (mark_x, mark_y, mark_x + length, mark_y), mark_color, 1)

        # Multiple fine molded lines supply the original panel's relief.
        for rad, ytop, color, width in (
            (60, 56, (239, 231, 206, 215), 2),
            (57, 60, (100, 96, 81, 160), 2),
            (55, 62, (224, 216, 191, 190), 1),
        ):
            p = arch_shape(cx, rad, ytop, 117, 278)
            line(d, p[1:-1], color, width)
            line(d, (cx - rad, 116, cx - rad, 277), color, width)
            line(d, (cx + rad, 116, cx + rad, 277), color, width)

        # Fine brick joints on the outer concentric arch. No symbols or
        # painted equipment are placed in the alcoves.
        outer = arch_shape(cx, 63, 54, 115, 279)[2:-1]
        inner = arch_shape(cx, 59, 59, 115, 279)[2:-1]
        for j in range(4, len(outer) - 3, 6):
            line(d, (outer[j], inner[j]), (82, 69, 58, 150), 1)

        # An engaged pier at each bay edge is quiet beside the larger opening.
        px = round(left)
        d.rectangle((px, 111, px + 6, 280), fill=(130, 127, 109, 255))
        line(d, (px + 1, 112, px + 1, 278), (233, 227, 204, 210), 2)
        line(d, (px + 7, 112, px + 7, 278), (72, 72, 63, 125), 1)

    d.rectangle((1120, 111, 1123, 274), fill=(130, 127, 109, 255))
    line(d, (1120, 112, 1120, 274), (234, 228, 205, 180), 1)
    line(d, (1123, 112, 1123, 274), (69, 67, 55, 160), 1)

    # Broad continuous cornice, positioned exactly above the equipment row.
    d.rectangle((0, 275, W - 1, 281), fill=(220, 213, 186, 255))
    line(d, (0, 275, W - 1, 275), (245, 237, 211, 240), 2)
    line(d, (0, 281, W - 1, 281), (90, 86, 70, 240), 3)
    d.rectangle((0, 284, W - 1, 290), fill=(116, 111, 91, 255))
    line(d, (0, 285, W - 1, 285), (229, 219, 190, 180), 2)
    line(d, (0, 290, W - 1, 290), (68, 66, 54, 220), 2)

    # One full-width blank equipment pocket under each unit. Its center is
    # identical to the upper alcove's center, and the shaded depth allows the
    # game's own weapon/armour/resource icons to remain readable over it.
    for bay in range(8):
        left = bay * PITCH
        x0, x1 = round(left + 8), round(left + PITCH - 8)
        pocket = texture((x1 - x0 + 1, 99), rgb("bab6a2"), SEED + 30 + bay, 11, 5)
        pocket_pixels = pocket.load()
        for yy in range(pocket.height):
            top_shadow = max(0, 49 - yy * 2)
            for xx in range(pocket.width):
                edge_shadow = max(0, 18 - min(xx, pocket.width - 1 - xx) * 2)
                r, g, b, _ = pocket_pixels[xx, yy]
                shade = top_shadow + edge_shadow
                pocket_pixels[xx, yy] = (r - shade, g - shade, b - shade, 255)
        image.paste(pocket, (x0, 291))
        d = ImageDraw.Draw(image, "RGBA")
        line(d, (x0, 293, x1, 293), (100, 96, 80, 255), 2)
        line(d, (x0 + 1, 295, x1 - 1, 295), (203, 196, 170, 255), 1)
        line(d, (x0 + 1, 297, x0 + 1, 389), (222, 215, 190, 255), 1)
        line(d, (x1 - 1, 297, x1 - 1, 389), (111, 107, 91, 255), 1)

        # Stone dividers continue down the entire row like the Barracks art.
        px = round(left)
        d.rectangle((px, 291, px + 7, 389), fill=(190, 184, 161, 255))
        line(d, (px, 291, px, 389), (232, 227, 200, 205), 2)
        line(d, (px + 7, 291, px + 7, 389), (67, 65, 52, 210), 2)

    d.rectangle((1120, 291, 1123, 389), fill=(190, 184, 161, 255))
    line(d, (1120, 291, 1120, 389), (230, 225, 197, 180), 1)

    # Stone flecks and tiny chips break the digital sharpness without adding
    # any iconographic content to either row.
    d = ImageDraw.Draw(image, "RGBA")
    for _ in range(1700):
        x, y = rng.randrange(W), rng.randrange(52, H)
        if y < 282 and 14 < (x % PITCH) < 126:
            continue
        color = (246, 239, 213, rng.randrange(24, 65)) if rng.randrange(2) else (69, 65, 52, rng.randrange(17, 52))
        d.point((x, y), fill=color)

    # Paint subpixel shaded strokes over a solid masonry undercoat.  Pillow's
    # direct RGBA strokes carry their own alpha, so this keeps every pocket
    # fully opaque while retaining the deliberately transparent crenel gaps.
    undercoat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    clipped_texture(undercoat, wall_mask, rgb("bdbba9"), SEED + 1, 12, 7)
    undercoat.alpha_composite(image)
    image = undercoat

    # The strip ends at 1124 px; no right-hand detail/AIV window is included.
    image.save(OUT, optimize=True)
    logical = Image.new("RGBA", (800, 195), (0, 0, 0, 0))
    logical.alpha_composite(image.resize((562, 195), Image.Resampling.LANCZOS), (0, 0))
    logical.save(REVIEW, optimize=True)
    print(OUT)
    print(REVIEW)


if __name__ == "__main__":
    make()
