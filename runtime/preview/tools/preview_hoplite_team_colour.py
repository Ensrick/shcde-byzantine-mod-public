"""Make a 1:1, shader-equation palette proof from finished Hoplite frames.

This is an offline prediction, not an in-game screenshot. The palette constants
were read from installed spriteLoader.defaultColours; owner-to-index mappings
can vary with game settings. No game files are written.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
PALETTE = [
    (0.690, 0.590, 0.170),
    (0.800, 0.109, 0.219),
    (0.058, 0.572, 0.831),
    (0.945, 0.478, 0.121),
    (1.000, 0.823, 0.137),
    (0.654, 0.156, 0.764),
    (0.435, 0.435, 0.435),
    (0.274, 0.992, 0.984),
    (0.301, 0.831, 0.129),
    (0.435, 0.435, 0.435),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=HERE.parent / "out" / "hoplite_team_colour")
    parser.add_argument("--group", default="walk")
    parser.add_argument("--key", default="walk_p01_f3")
    parser.add_argument("--file", default="body_pikeman",
                        help="packed carrier file, including optional body_pikeman_alert/rest")
    parser.add_argument("--frames-root", type=Path,
                        help="finished source-frame folder; defaults to <root>/frames")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mask-strength", type=float,
                        help="preview unfinished frames before packing; otherwise read the packed manifest")
    args = parser.parse_args()
    frame_dir = (args.frames_root or args.root / "frames") / args.group
    packed = args.root / "units" / "Hoplite" / args.file / "manifest.json"
    strength = args.mask_strength
    if strength is None:
        manifest = json.loads(packed.read_text(encoding="utf-8"))
        strength = float(manifest["teamMaskStrength"])
    if not 0 < strength <= 1:
        raise ValueError(f"invalid team mask strength: {strength}")
    colour = np.asarray(Image.open(frame_dir / f"{args.key}.png").convert("RGBA"), dtype=np.float64)
    mask = np.asarray(Image.open(frame_dir / f"{args.key}_m.png").convert("RGBA"), dtype=np.float64)
    if colour.shape != mask.shape or not np.array_equal(colour[:, :, 3], mask[:, :, 3]):
        raise ValueError("colour/mask size or alpha differs")
    red = np.rint(mask[:, :, 0:1] * strength) / 255.0
    body = Image.fromarray(colour.astype(np.uint8), "RGBA")
    bounds = body.getchannel("A").getbbox()
    if not bounds:
        raise ValueError("empty sprite")
    left, top, right, bottom = bounds
    pad = 6
    crop = (max(0, left - pad), max(0, top - pad), min(body.width, right + pad),
            min(body.height, bottom + pad))
    tile_w, tile_h = crop[2] - crop[0] + 16, crop[3] - crop[1] + 23
    sheet = Image.new("RGB", (tile_w * 5, tile_h * 2 + 27), (44, 42, 39))
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 7), f"{args.key} | native palette | mask {strength:.2f} | 1:1 pixels",
              fill="white")
    for index, team in enumerate(PALETTE):
        tinted = colour.copy()
        tinted[:, :, :3] = np.rint(colour[:, :, :3] * ((1.0 - red) + red * np.array(team)))
        sprite = Image.fromarray(tinted.astype(np.uint8), "RGBA").crop(crop)
        tile = Image.new("RGBA", sprite.size, (103, 95, 83, 255))
        tile.alpha_composite(sprite)
        x, y = (index % 5) * tile_w + 8, (index // 5) * tile_h + 27
        sheet.paste(tile.convert("RGB"), (x, y))
        draw.text((x, y + sprite.height + 3), f"Palette {index}", fill="white")
    output = args.out or args.root / f"{args.key}_all_palette_native.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    print(output)


if __name__ == "__main__":
    main()
