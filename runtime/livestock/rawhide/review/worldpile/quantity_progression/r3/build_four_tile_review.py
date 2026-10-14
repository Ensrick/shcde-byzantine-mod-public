"""Show a proposed Rawhide progression on a fixed four-tile footprint.

Read-only visualization. The native goods quartet-to-world mapping is not yet
verified, so this script deliberately does not present a native comparison.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
SAMPLES = (1, 2, 3, 4, 8, 12, 24, 36, 40, 44, 48)
TOKEN_SIZE = (16, 12)
PARCEL_SIZE = (24, 19)
LOOSE_SIZES = {1: TOKEN_SIZE, 2: (18, 14), 3: (21, 16)}


def font(size: int):
    for path in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def hide_token() -> Image.Image:
    source = Image.open(HERE / "folded_hide_token.png").convert("RGBA")
    bound = source.getchannel("A").point(lambda v: 255 if v >= 12 else 0).getbbox()
    if not bound:
        raise ValueError("Missing visible hide token")
    crop = source.crop(bound)
    crop.putalpha(crop.getchannel("A").point(lambda v: 0 if v < 12 else v))
    return crop.resize(TOKEN_SIZE, Image.Resampling.LANCZOS)


def parcel_token() -> Image.Image:
    source = Image.open(HERE / "four_hide_parcel_tan.png").convert("RGBA")
    bound = source.getchannel("A").point(lambda v: 255 if v >= 12 else 0).getbbox()
    if not bound:
        raise ValueError("Missing visible four-hide parcel")
    crop = source.crop(bound)
    crop.putalpha(crop.getchannel("A").point(lambda v: 0 if v < 12 else v))
    return crop.resize(PARCEL_SIZE, Image.Resampling.LANCZOS)


def loose_stack(amount: int) -> Image.Image:
    """Use a separate source for each count so all front edges stay legible."""
    name = {1: "folded_hide_token.png", 2: "two_loose_hides.png",
            3: "three_loose_hides.png"}[amount]
    source = Image.open(HERE / name).convert("RGBA")
    bound = source.getchannel("A").point(lambda v: 255 if v >= 12 else 0).getbbox()
    if not bound:
        raise ValueError(f"Missing visible loose-hide stack: {name}")
    crop = source.crop(bound)
    crop.putalpha(crop.getchannel("A").point(lambda v: 0 if v < 12 else v))
    return crop.resize(LOOSE_SIZES[amount], Image.Resampling.LANCZOS)


def rawhide_pile(amount: int, token: Image.Image,
                 parcel: Image.Image) -> Image.Image:
    """Four hides per parcel; nine tidy parcels at 36, then loose top hides.

    This is an art proposal. The game's good-5 world count mapping and pivots
    remain unverified. One loose hide is 16 px wide, one-quarter map-tile span.
    """
    if not 1 <= amount <= 48:
        raise ValueError(amount)
    canvas = Image.new("RGBA", (64, 110))
    parcel_count = min(amount // 4, 9)
    loose_count = (amount % 4) if amount <= 36 else amount - 36

    # Nine block-like packages form a projected 3x3 square, centred on the
    # four-tile diamond. Sorted back-to-front so each front edge remains clear.
    placements = []
    for index in range(parcel_count):
        row, col = divmod(index, 3)
        cx = 32 + (col - row) * 10
        bottom = 90 + (row + col) * 5
        placements.append((bottom, cx - PARCEL_SIZE[0] // 2,
                           bottom - PARCEL_SIZE[1]))
    for _bottom, x, y in sorted(placements):
        canvas.alpha_composite(parcel, (x, y))

    if amount <= 36:
        # Before a parcel is complete, loose hides collect in its next slot.
        row, col = divmod(parcel_count, 3)
        cx = 32 + (col - row) * 10
        bottom = 90 + (row + col) * 5
        if loose_count:
            # Three visible untied layers reach 21x16, just shy of the parcel.
            loose = loose_stack(loose_count)
            canvas.alpha_composite(loose, (cx - loose.width // 2,
                                           bottom - loose.height))
    else:
        # Above 36, leave the nine tied parcels neat and add a visibly uneven
        # heap of 1–12 untied hides on top, rather than a tenth tidy parcel.
        offsets = ((-16, 4), (4, 2), (-6, 0), (14, 3), (-20, 6),
                   (0, -1), (17, 3), (-10, -3), (7, -4),
                   (-3, -6), (11, -2), (-15, -6))
        for index in range(loose_count):
            dx, dy = offsets[index]
            canvas.alpha_composite(token, (32 + dx - 8, 72 + dy))
    return canvas


def make_early_board(output: Path, token: Image.Image,
                     parcel: Image.Image) -> None:
    """Check the author-requested 1/2/3 loose hides to four-hide parcel handoff."""
    counts = (1, 2, 3, 4)
    scale = 11
    board = Image.new("RGB", (1200, 440), (25, 29, 28))
    draw = ImageDraw.Draw(board)
    draw.text((24, 15), "RAWHIDE: ONE THROUGH FOUR", font=font(27),
              fill=(242, 234, 215))
    draw.text((24, 52), "Same 64x32 four-tile footprint and native sprite scale in every panel",
              font=font(16), fill=(190, 199, 187))
    for i, count in enumerate(counts):
        x = 22 + i * 294
        draw.rounded_rectangle((x, 91, x + 277, 413), radius=8,
                               fill=(38, 43, 40), outline=(96, 106, 96))
        draw.text((x + 12, 102), f"{count} hide{'s' if count != 1 else ''}",
                  font=font(21), fill=(242, 234, 215))
        if count == 4:
            draw.text((x + 12, 130), "one tied parcel", font=font(14),
                      fill=(222, 189, 130))
        crop = parcel if count == 4 else loose_stack(count)
        zoom = crop.resize((crop.width * scale, crop.height * scale),
                           Image.Resampling.NEAREST)
        board.paste(zoom, (x + (277 - zoom.width) // 2, 165), zoom)
        draw.text((x + 12, 385), f"visible width {crop.width} / 64 px",
                  font=font(13), fill=(190, 199, 187))
    board.save(output)

    # A second sheet shows the high-resolution sources; the tiny native
    # sprite alone cannot show whether the hide count and rope are correct.
    detail = Image.new("RGB", (1200, 410), (25, 29, 28))
    d = ImageDraw.Draw(detail)
    d.text((24, 15), "RAWHIDE: SOURCE DETAIL", font=font(27),
           fill=(242, 234, 215))
    d.text((24, 52), "Loose layers at 1, 2, 3; wrapped and tied only at 4. Relative widths preserved.",
           font=font(16), fill=(190, 199, 187))
    source_names = ("folded_hide_token.png", "two_loose_hides.png",
                    "three_loose_hides.png", "four_hide_parcel_tan.png")
    for i, (count, name) in enumerate(zip(counts, source_names)):
        x = 22 + i * 294
        d.rounded_rectangle((x, 91, x + 277, 384), radius=8,
                            fill=(38, 43, 40), outline=(96, 106, 96))
        d.text((x + 12, 102), f"{count} hide{'s' if count != 1 else ''}",
               font=font(21), fill=(242, 234, 215))
        source = Image.open(HERE / name).convert("RGBA")
        bound = source.getchannel("A").point(lambda v: 255 if v >= 12 else 0).getbbox()
        crop = source.crop(bound)
        target_width = LOOSE_SIZES[count][0] * 11 if count < 4 else PARCEL_SIZE[0] * 11
        target_height = round(crop.height * target_width / crop.width)
        zoom = crop.resize((target_width, target_height), Image.Resampling.LANCZOS)
        if target_height > 220:
            raise AssertionError(f"Source detail too tall: {name}: {zoom.size}")
        detail.paste(zoom, (x + (277 - zoom.width) // 2,
                            160 + (215 - zoom.height) // 2), zoom)
        d.text((x + 12, 355), "TIED" if count == 4 else "UNTIED",
               font=font(14), fill=(222, 189, 130))
    detail.save(output.with_name("rawhide_1_to_4_detail.png"))


def footprint(draw: ImageDraw.ImageDraw, x: int, y: int, scale: int = 2) -> None:
    """A four-map-tile diamond, not Stockpile floor artwork."""
    def pt(a: int, b: int) -> tuple[int, int]:
        return x + a * scale, y + b * scale
    ink = (117, 152, 144)
    draw.line([pt(32, 0), pt(64, 16), pt(32, 32), pt(0, 16), pt(32, 0)],
              fill=ink, width=1)
    draw.line([pt(16, 8), pt(48, 24)], fill=ink, width=1)
    draw.line([pt(48, 8), pt(16, 24)], fill=ink, width=1)


def card(out: Image.Image, draw: ImageDraw.ImageDraw, x: int, y: int,
         amount: int, sprite: Image.Image) -> None:
    w, h = 162, 296
    draw.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=7,
                           fill=(37, 42, 40), outline=(88, 100, 93), width=1)
    draw.text((x + 10, y + 8), f"{amount} / 48", font=font(18),
              fill=(244, 239, 220))
    # The reference diamond is exactly 64x32 source pixels, twice native size.
    ground_bottom = y + h - 15
    footprint(draw, x + (w - 128) // 2, ground_bottom - 64)
    scaled = sprite.resize((sprite.width * 2, sprite.height * 2), Image.Resampling.NEAREST)
    if scaled.height > h - 40:
        raise ValueError(f"Rawhide {amount} exceeds the common art scale: {sprite.size}")
    out.paste(scaled, (x + (w - scaled.width) // 2, ground_bottom - scaled.height), scaled)


def make_board(output: Path) -> None:
    token = hide_token()
    parcel = parcel_token()
    # Regression against the rejected v1: one unit must stay inside one of the
    # sixteen quarter-tile microcells. The old single hide covered 64px wide.
    one = rawhide_pile(1, token, parcel)
    visible = one.getchannel("A").getbbox()
    if visible is None or visible[2] - visible[0] > 18:
        raise AssertionError(f"One Rawhide exceeds 1/4 map tile: {visible}")
    full = rawhide_pile(48, token, parcel)
    full_width = full.getchannel("A").getbbox()[2] - full.getchannel("A").getbbox()[0]
    if full_width < 55:
        raise AssertionError(f"48 Rawhide fails to fill four-tile footprint: {full_width}")
    early = [rawhide_pile(i, token, parcel).getchannel("A").getbbox()
             for i in range(1, 5)]
    widths = [box[2] - box[0] for box in early]
    if widths[2] < widths[3] - 4 or widths[2] >= widths[3]:
        raise AssertionError(f"Three hides are not just shy of one parcel: {widths}")

    left, top, step_x, step_y = 22, 120, 170, 323
    width = left + 6 * step_x + 15
    height = top + 2 * step_y + 85
    out = Image.new("RGB", (width, height), (22, 27, 27))
    draw = ImageDraw.Draw(out)
    draw.text((22, 18), "RAWHIDE STOCKPILE PROPOSAL", font=font(28),
              fill=(245, 238, 218))
    draw.text((22, 55), "Four hides per tan parcel; 36 tidy, then loose hides above · art at 2x native pixels",
              font=font(16), fill=(183, 196, 183))
    draw.text((22, 79), "The diamond is a technical 2x2 tile guide, not game floor art.",
              font=font(15), fill=(183, 196, 183))
    for i, amount in enumerate(SAMPLES):
        row, col = divmod(i, 6)
        sprite = rawhide_pile(amount, token, parcel)
        card(out, draw, left + col * step_x, top + row * step_y,
             amount, sprite)
    draw.text((22, height - 55),
              "One hide spans 16 px; three span 21 px; the four-hide parcel spans 24 px. Nine parcels = 36 hides.",
              font=font(15), fill=(183, 196, 183))
    draw.text((22, height - 31),
              "Review only. Native quartet placement, count mapping, and in-game pivot are unverified; no files are installed.",
              font=font(15), fill=(183, 196, 183))
    out.save(output)
    make_early_board(output.with_name("rawhide_1_to_4.png"), token, parcel)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    make_board(args.out)
    print(args.out)


if __name__ == "__main__":
    main()
