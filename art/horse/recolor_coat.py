"""Recolour only the exposed Quaternius horse coat in finished Byzantine sprites.

The material-ID pass (coat_mask.py) preserves the same pose/camera as the beauty
render. Its R/G/B identify Main/Main_Dark/Main_Light, while white is the lower
legs. The untouched pixels include hair, mane, tail, face details, tack, barding,
rider, team-colour art and the projected black ground shadow.
"""

import argparse
import csv
import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
COATS = ("Bay", "Black", "IronGrey", "Chestnut")
# Apparent sRGB palette at the source sprite lighting, not gamma-linear Blender
# diffuse values. Main/Dark/Light retain the source three-tone coat definition.
BASE = np.array([[0.480, 0.329, 0.196],
                 [0.367, 0.254, 0.154],
                 [0.607, 0.417, 0.248],
                 [0.480, 0.329, 0.196]], dtype=np.float32)
PALETTES = {
    "Bay": np.array([[0.480, 0.329, 0.196], [0.367, 0.254, 0.154],
                     [0.607, 0.417, 0.248], [0.155, 0.145, 0.139]], dtype=np.float32),
    "Black": np.array([[0.235, 0.226, 0.222], [0.175, 0.170, 0.168],
                       [0.305, 0.290, 0.280], [0.165, 0.158, 0.158]], dtype=np.float32),
    "IronGrey": np.array([[0.475, 0.486, 0.504], [0.365, 0.377, 0.397],
                          [0.590, 0.605, 0.625], [0.283, 0.294, 0.313]], dtype=np.float32),
    "Chestnut": np.array([[0.635, 0.323, 0.169], [0.494, 0.231, 0.109],
                          [0.768, 0.436, 0.230], [0.519, 0.237, 0.125]], dtype=np.float32),
}


def colourize(beauty: Image.Image, ids: Image.Image, coat: str) -> Image.Image:
    """Return RGBA with exact original alpha and unselected RGB bytes."""
    if coat not in PALETTES:
        raise ValueError(coat)
    if beauty.size != ids.size:
        raise ValueError(f"beauty/mask size differs: {beauty.size} / {ids.size}")
    original = np.asarray(beauty.convert("RGBA"), dtype=np.uint8)
    mask = np.asarray(ids.convert("RGBA"), dtype=np.float32) / 255.0
    rgb = mask[..., :3]
    alpha = mask[..., 3]
    # An antialiased lower-leg pixel is (L,L,L), potentially mixed with one
    # other coat ID. For material weights whose sum is <= alpha, white contributes
    # the extra 2L. Black occluders (tack, rider, barding) contribute zero.
    lower = np.clip((rgb.sum(axis=2) - alpha) / 2.0, 0.0, 1.0)
    weights = np.concatenate((np.maximum(rgb - lower[..., None], 0.0),
                              lower[..., None]), axis=2)
    total = np.clip(weights.sum(axis=2, keepdims=True), 0.0, 1.0)
    src = original[..., :3].astype(np.float32)
    ratios = PALETTES[coat] / BASE
    recoloured = np.clip(src[..., None, :] * ratios, 0, 255)
    out_rgb = src * (1.0 - total) + np.sum(weights[..., :, None] * recoloured, axis=2)
    result = original.copy()
    result[..., :3] = np.clip(np.rint(out_rgb), 0, 255).astype(np.uint8)
    return Image.fromarray(result, "RGBA")


def sample_sheet(args):
    with Image.open(args.beauty) as beauty, Image.open(args.mask) as ids:
        original = beauty.convert("RGBA")
        samples = [original] + [colourize(original, ids, coat) for coat in COATS]
    scale = 3
    margin = 14
    width, height = original.size
    sheet = Image.new("RGB", (len(samples) * (width * scale + margin) + margin,
                              height * scale + 2 * margin + 26), (37, 39, 42))
    draw = ImageDraw.Draw(sheet)
    for n, (label, sample) in enumerate(zip(("Original",) + COATS, samples)):
        x = margin + n * (width * scale + margin)
        layer = sample.resize((width * scale, height * scale), Image.Resampling.NEAREST)
        sheet.paste(layer, (x, margin + 26), layer)
        draw.text((x + 4, margin + 4), label, fill="white")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(args.out)


def read_rows(atlas):
    with (atlas / "frames.tsv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def border_mask(mask_root, row):
    slot, alt = int(row["slot"]), int(row["alt"])
    key = f"body_horse_archer-{slot}{'x' if alt else ''}_coat_m.png"
    return mask_root / "horse" / key


def cat_mask(mask_root, row, keys):
    key = keys[(int(row["slot"]), int(row["alt"]))]
    return mask_root / key[0] / (key[1] + "_coat_m.png")


def cat_keys():
    raw = REPO / "runtime" / "preview" / "out" / "cataphract" / "raw"
    keys = {}
    for file in sorted(raw.glob("*/frames.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        for frame in data["frames"]:
            name = frame["slot"].removeprefix("body_knight-")
            alt = name.endswith("x")
            slot = int(name[:-1] if alt else name)
            pair = (slot, int(alt))
            assert pair not in keys, pair
            keys[pair] = (file.parent.name, frame["key"])
    assert len(keys) == 2080, len(keys)
    return keys


def raw_crop(row, width, height, pivot):
    w, h = int(row["w"]), int(row["h"])
    left = round(pivot[0] - float(row["pivot_x"]) * w)
    bottom = round(pivot[1] + float(row["pivot_y"]) * h)
    top = bottom - h
    assert left >= 0 and top >= 0 and left + w <= width and bottom <= height, (row, pivot)
    return (left, top, left + w, bottom)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def build(args):
    base = args.base
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    rows = read_rows(base)
    unit, expected = ("BorderRider", 1552) if args.unit == "border" else ("Cataphract", 2080)
    assert manifest["unit"] == unit and len(rows) == expected
    keymap = cat_keys() if args.unit == "cat" else None
    pivot = (128, 185) if args.unit == "border" else (192, 240)
    canvas = (512, 512) if args.unit == "border" else (384, 384)
    rows_by_page = {}
    for row in rows:
        rows_by_page.setdefault(int(row["page"]), []).append(row)
    # Verify all mask files before writing any coat atlas.
    for row in rows:
        path = border_mask(args.mask_root, row) if args.unit == "border" else cat_mask(args.mask_root, row, keymap)
        if not path.is_file():
            raise FileNotFoundError(path)
    for coat in COATS:
        destination = args.out / coat / manifest["file"]
        destination.mkdir(parents=True, exist_ok=True)
        pages = []
        recoloured_pixels = 0
        for page_num, info in enumerate(manifest["pages"]):
            with Image.open(base / info["name"]) as source:
                page = source.convert("RGBA")
            for row in rows_by_page[page_num]:
                mask_path = border_mask(args.mask_root, row) if args.unit == "border" else cat_mask(args.mask_root, row, keymap)
                with Image.open(mask_path) as mask_image:
                    size = mask_image.size
                    if args.unit == "border":
                        # Border death and arrow-death use a larger canvas.
                        assert size in ((256, 256), (512, 512))
                    else:
                        assert size == canvas
                    box = raw_crop(row, *size, (pivot[0] + (size[0] - 256) // 2,
                                                     pivot[1] + (size[1] - 256) // 2)
                                   if args.unit == "border" and size[0] == 512 else pivot)
                    id_crop = mask_image.convert("RGBA").crop(box)
                x, y = int(row["x"]), page.height - int(row["y"]) - int(row["h"])
                rect = (x, y, x + int(row["w"]), y + int(row["h"]))
                before = page.crop(rect)
                after = colourize(before, id_crop, coat)
                page.paste(after, (x, y))
                recoloured_pixels += int(np.count_nonzero(np.asarray(id_crop)[..., :3]))
            page_path = destination / info["name"]
            page.save(page_path, optimize=True)
            mask_path = destination / info["mask"]
            if not mask_path.exists() or sha(mask_path) != info["maskSha256"]:
                shutil.copy2(base / info["mask"], mask_path)
            pages.append(dict(info, sha256=sha(page_path)))
            print(coat, "page", page_num, "done", flush=True)
        shutil.copy2(base / "frames.tsv", destination / "frames.tsv")
        rebuilt = dict(manifest, pages=pages, horseCoat={"name": coat, "sourceAtlasSha256": sha(base / "manifest.json"),
                                                     "materialIdPass": "art/horse/coat_mask.py",
                                                     "compositor": "art/horse/recolor_coat.py",
                                                     "recolouredChannelPixels": recoloured_pixels})
        (destination / "manifest.json").write_text(json.dumps(rebuilt, indent=1) + "\n", encoding="utf-8")
        print(coat, "atlas complete", destination, recoloured_pixels, flush=True)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sample = sub.add_parser("sample")
    sample.add_argument("--beauty", type=Path, required=True)
    sample.add_argument("--mask", type=Path, required=True)
    sample.add_argument("--out", type=Path, required=True)
    pack = sub.add_parser("build")
    pack.add_argument("--unit", choices=("border", "cat"), required=True)
    pack.add_argument("--base", type=Path, required=True)
    pack.add_argument("--mask-root", type=Path, required=True)
    pack.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    (sample_sheet if args.command == "sample" else build)(args)


if __name__ == "__main__":
    main()
