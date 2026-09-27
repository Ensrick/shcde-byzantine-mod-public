"""Review private Border Rider atlas source frames at 1:1 carrier pixel scale."""

import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import team_mask_pixels

HERE = Path(__file__).resolve().parent
RAW = HERE / "_work" / "private_frames"
ATLAS = HERE / "_work" / "private_atlas" / "index.json"
OUT = HERE / "review" / "private_carrier_native_scale.png"
SIZE, TITLE = 256, 28
SAMPLES = (
    ("ride", "ride", 5, "ride", 5),
    ("idle", "idle", 13, "idle", 13),
    ("stand shot", "standing_shot", 13, "shot", 19),
    ("move shot", "moving_shot", 5, "shot", 19),
    ("spear melee", "melee", 7, "melee", 7),
    ("plain death", "death", 11, "death", 11),
    ("arrow death", "arrow_death", 11, "arrow_death", 11),
    ("corpse", "death", 23, "death", 23),
)
SEQUENCES = {"ride": 32, "idle": 32, "standing_shot": 32,
             "moving_shot": 32, "melee": 18, "death": 24, "arrow_death": 24}
BASE = {"ride": 0, "melee": 128, "moving_shot": 272, "shot": 272,
        "death": 560, "arrow_death": 752, "standing_shot": 944, "idle": 1200}
PREFIX = {"horse": "body_horse_archer", "rider": "body_horse_archer_top"}
BLOCK_MODE = {"ride": "mounted", "moving_shot": "mounted",
              "idle": "idle", "standing_shot": "idle",
              "death": "death", "arrow_death": "death_arrow",
              "melee": "actions", "shot": "actions"}


def frame(layer, block, index, facing, alternate=False):
    slot = BASE[block] + index * 8 + facing
    suffix = "x" if alternate else ""
    return Image.open(RAW / layer / f"{PREFIX[layer]}-{slot}{suffix}.png").convert("RGBA")


def strict_roundtrip(atlas):
    """Prove the saved page, mask, TSV and pivot still reconstruct every source."""
    rows = {}
    for layer in PREFIX:
        table = ATLAS.parent / layer / "frames.tsv"
        with table.open(newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file, delimiter="\t")
            for row in reader:
                key = (layer, int(row["slot"]), bool(int(row["alt"])))
                assert key not in rows, key
                rows[key] = row
    records = atlas["sprites"]
    assert len(rows) == len(records) == 2848
    for page in atlas["pages"]:
        layer, page_number = page["layer"], page["page"]
        with Image.open(ATLAS.parent / page["path"]) as colour_file, \
                Image.open(ATLAS.parent / page["mask"]) as mask_file:
            colour, mask = colour_file.convert("RGBA"), mask_file.convert("RGBA")
            width, height = page["size"]
            assert colour.size == mask.size == (width, height)
            assert (mask.getchannel("R").getbbox() is None) == (layer == "horse")
            for record in (r for r in records if r["layer"] == layer and r["page"] == page_number):
                r = record["rect"]
                key = (layer, record["slot"], record["alternate"])
                row = rows[key]
                assert tuple(int(row[k]) for k in ("page", "x", "y", "w", "h")) == \
                       (page_number, r["x"], r["y"], r["w"], r["h"]), key
                x, top = r["x"], height - r["y"] - r["h"]
                box = (x, top, x + r["w"], top + r["h"])
                assert 0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height, key
                saved = colour.crop(box)
                saved_mask = mask.crop(box)
                with Image.open(RAW / layer / (record["name"] + ".png")) as file:
                    source = file.convert("RGBA")
                source_box = source.getchannel("A").getbbox()
                assert source_box is not None and saved.tobytes() == source.crop(source_box).tobytes(), key
                assert saved_mask.getchannel("A").tobytes() == saved.getchannel("A").tobytes(), key
                if layer == "rider":
                    with Image.open(RAW / layer / (record["name"] + "_m.png")) as raw_file:
                        raw_crop = raw_file.convert("RGBA").crop(source_box)
                    expected_mask = team_mask_pixels.from_id(source.crop(source_box), raw_crop)
                    assert saved_mask.tobytes() == expected_mask.tobytes(), key
                    assert saved_mask.getchannel("R").getbbox() is not None, key
                else:
                    assert saved_mask.getchannel("R").getbbox() is None, key
                camera = atlas["render_modes"][BLOCK_MODE[record["block"]]]
                px = camera["ground_pivot_px_top_left"][0] - source_box[0]
                py = source_box[3] - camera["ground_pivot_px_top_left"][1]
                assert abs(record["pivot_px"]["x"] - px) < 0.001 and \
                       abs(record["pivot_px"]["y"] - py) < 0.001, key
                assert abs(float(row["pivot_x"]) - px / r["w"]) < 1e-6 and \
                       abs(float(row["pivot_y"]) - py / r["h"]) < 1e-6, key
                assert float(row["ppu"]) == atlas["pixelsPerUnit"], key
    print("PASS: saved page pixels, team-mask IDs/alpha, TSV rects and pivots reconstruct all 2,848 sources")


def sequence_pair(block, update, facing):
    if block == "ride":
        p, alt = divmod(update, 2)
        # GameMap only requests the x alternate for GM 199 (horse). GM 194
        # always receives the primary rider slot for this movement step.
        return frame("horse", "ride", p, facing, bool(alt)), frame("rider", "ride", p, facing)
    if block == "moving_shot":
        p, alt = divmod(update, 2)
        return frame("horse", "moving_shot", p, facing, bool(alt)), frame("rider", "shot", update, facing)
    if block == "standing_shot":
        return frame("horse", "standing_shot", update, facing), frame("rider", "shot", update, facing)
    return frame("horse", block, update, facing), frame("rider", block, update, facing)


def sequence_sheets(font, render_modes, blocks=None):
    made = []
    for block, count in SEQUENCES.items():
        if blocks is not None and block not in blocks:
            continue
        size = 512 if block in ("death", "arrow_death") else SIZE
        pivot = render_modes[BLOCK_MODE[block]]["ground_pivot_px_top_left"]
        rows_per_facing = (count + 7) // 8
        sheet = Image.new("RGBA", (8 * size, 2 * rows_per_facing * (size + TITLE)), (28, 28, 30, 255))
        draw = ImageDraw.Draw(sheet)
        for face_row, facing in enumerate((1, 3)):
            for update in range(count):
                horse, rider = sequence_pair(block, update, facing)
                assert horse.size == rider.size == (size, size), (block, update, facing)
                composed = Image.alpha_composite(horse, rider)
                matte = Image.new("RGBA", (size, size), (128, 112, 80, 255))
                matte.alpha_composite(composed)
                row = face_row * rows_per_facing + update // 8
                x, y = (update % 8) * size, row * (size + TITLE)
                sheet.alpha_composite(matte, (x, y + TITLE))
                draw.text((x + 6, y + 6), f"{block} {update + 1} f{facing}", font=font, fill="white")
                draw.line((x + pivot[0] - 4, y + TITLE + pivot[1],
                           x + pivot[0] + 4, y + TITLE + pivot[1]), fill=(25, 24, 21, 255))
        destination = HERE / "review" / f"private_sequence_{block}.png"
        sheet.save(destination, compress_level=4)
        made.append(destination)
    return made


def cross_facing_sheets(font, pivot):
    """The carrier may aim the rider independently of the horse's direction."""
    made = []
    for label, horse_block, index in (("standing", "standing_shot", 13),
                                       ("moving", "moving_shot", 5)):
        sheet = Image.new("RGBA", (8 * SIZE, 8 * (SIZE + TITLE)), (28, 28, 30, 255))
        draw = ImageDraw.Draw(sheet)
        for horse_facing in range(8):
            for rider_facing in range(8):
                horse = frame("horse", horse_block, index, horse_facing)
                rider = frame("rider", "shot", 19, rider_facing)
                composed = Image.alpha_composite(horse, rider)
                matte = Image.new("RGBA", (SIZE, SIZE), (128, 112, 80, 255))
                matte.alpha_composite(composed)
                x, y = rider_facing * SIZE, horse_facing * (SIZE + TITLE)
                sheet.alpha_composite(matte, (x, y + TITLE))
                draw.text((x + 6, y + 6), f"horse {horse_facing} / rider {rider_facing}",
                          font=font, fill="white")
                draw.line((x + pivot[0] - 4, y + TITLE + pivot[1],
                           x + pivot[0] + 4, y + TITLE + pivot[1]), fill=(25, 24, 21, 255))
        destination = HERE / "review" / f"private_cross_facing_{label}.png"
        sheet.save(destination, compress_level=4)
        made.append(destination)
    return made


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sequence", choices=SEQUENCES,
                        help="Render only one native-cadence sequence without atlas round-trip checks")
    args = parser.parse_args()
    if args.sequence:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
        atlas = json.loads(ATLAS.read_text(encoding="utf-8"))
        for destination in sequence_sheets(font, atlas["render_modes"], {args.sequence}):
            print(destination)
        return
    atlas = json.loads(ATLAS.read_text(encoding="utf-8"))
    assert atlas["slot_count"] == {"horse": 1552, "rider": 1296}
    for page in atlas["pages"]:
        for field, digest in (("path", "colour_sha256"), ("mask", "mask_sha256")):
            source = ATLAS.parent / page[field]
            assert sha256(source.read_bytes()).hexdigest().upper() == page[digest], source
    strict_roundtrip(atlas)
    render_modes = atlas["render_modes"]
    living_pivot = render_modes["mounted"]["ground_pivot_px_top_left"]
    review_pivot = render_modes["death"]["ground_pivot_px_top_left"]
    assert render_modes["death"]["canvas_px"] == [512, 512]
    assert all(render_modes[mode]["canvas_px"] == [256, 256]
               for mode in ("mounted", "idle", "actions"))
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    cell = 512
    sheet = Image.new("RGBA", (cell * len(SAMPLES), 2 * (cell + TITLE)), (28, 28, 30, 255))
    draw = ImageDraw.Draw(sheet)
    for row, facing in enumerate((1, 3)):
        for col, (name, hb, hp, rb, rp) in enumerate(SAMPLES):
            horse = frame("horse", hb, hp, facing)
            rider = frame("rider", rb, rp, facing)
            composed = Image.alpha_composite(horse, rider)
            assert composed.getchannel("A").getbbox(), (name, facing)
            source_pivot = render_modes[BLOCK_MODE[hb]]["ground_pivot_px_top_left"]
            offset = (round(review_pivot[0] - source_pivot[0]), round(review_pivot[1] - source_pivot[1]))
            matte = Image.new("RGBA", (cell, cell), (128, 112, 80, 255))
            matte.alpha_composite(composed, offset)
            x, y = col * cell, row * (cell + TITLE)
            sheet.alpha_composite(matte, (x, y + TITLE))
            draw.text((x + 6, y + 6), f"{name} f{facing}", font=font, fill="white")
            draw.line((x + review_pivot[0] - 4, y + TITLE + review_pivot[1],
                       x + review_pivot[0] + 4, y + TITLE + review_pivot[1]), fill=(25, 24, 21, 255))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print(OUT)
    for destination in sequence_sheets(font, render_modes):
        print(destination)
    for destination in cross_facing_sheets(font, living_pivot):
        print(destination)


if __name__ == "__main__":
    main()
