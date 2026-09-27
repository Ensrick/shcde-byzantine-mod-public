"""Native-size red/blue continuity sheet for the main and four optional tracks.

This applies the preview's multiplicative team-colour RGB equation to actual
finished PNGs. It is a shader approximation for art review, not a game capture.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


REPO = Path(__file__).resolve().parents[5]
OUT = REPO / "runtime" / "preview" / "out"
SAMPLES = (
    ("Main idle", "hoplite_team_colour", "hoplite_archer_colour_candidate", "idle", "idle_p01_f3"),
    ("B4 alert", "hoplite_team_colour_alert", "hoplite_archer_colour_alert", "alert_private", "alert_private_p10_f3"),
    ("B4 rest", "hoplite_team_colour_rest", "hoplite_archer_colour_rest", "rest_private", "rest_private_p12_f3"),
    ("B4 dig", "hoplite_team_colour_dig", "hoplite_archer_colour_dig", "dig_private", "dig_private_p08_f3"),
    ("B3 jog", "hoplite_team_colour_jog", "hoplite_archer_colour_jog", "jog_private", "jog_private_p04_f3"),
)
TEAM = {
    "red": (0.800, 0.109, 0.219),
    "blue": (0.058, 0.572, 0.831),
}
TILE = (160, 220)
PIVOT = (90, 188)


def tinted(root, group, key, strength, team):
    folder = OUT / root / "frames" / group
    colour = np.asarray(Image.open(folder / f"{key}.png").convert("RGBA"), dtype=np.float64)
    mask = np.asarray(Image.open(folder / f"{key}_m.png").convert("RGBA"), dtype=np.float64)
    if colour.shape != mask.shape or colour.shape != (384, 384, 4):
        raise ValueError(f"{root}/{key}: source dimensions differ")
    if not np.array_equal(colour[:, :, 3], mask[:, :, 3]):
        raise ValueError(f"{root}/{key}: mask and colour alpha differ")
    amount = strength * mask[:, :, 0:1] / 255.0
    colour[:, :, :3] = np.rint(colour[:, :, :3] *
                                (1.0 - amount + amount * np.asarray(team)))
    sprite = Image.fromarray(colour.astype(np.uint8), "RGBA")
    sprite = sprite.resize((346, 346), Image.Resampling.NEAREST)  # 0.90 world scale
    cell = Image.new("RGBA", TILE, (104, 97, 86, 255))
    dx, dy = PIVOT[0] - round(192 * 0.9), PIVOT[1] - round(240 * 0.9)
    left, top = max(0, -dx), max(0, -dy)
    right, bottom = min(sprite.width, TILE[0] - dx), min(sprite.height, TILE[1] - dy)
    if right > left and bottom > top:
        cell.alpha_composite(sprite.crop((left, top, right, bottom)), (dx + left, dy + top))
    return cell.convert("RGB")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=OUT / "hoplite_archer_colour_optional_review.png")
    args = p.parse_args()
    labels = ("Old 0.76 / red", "Archer-match / red", "Old 0.76 / blue", "Archer-match / blue")
    label_w, header_h, row_h = 118, 38, 244
    sheet = Image.new("RGB", (label_w + 4 * TILE[0], header_h + len(SAMPLES) * row_h), (39, 38, 36))
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 5), "Hoplite colour continuity: actual 1:1 finished sprites, simulated team shader", fill="white")
    for col, label in enumerate(labels):
        draw.text((label_w + col * TILE[0] + 2, 22), label, fill="white")
    for row, (label, old, new, group, key) in enumerate(SAMPLES):
        y = header_h + row * row_h
        draw.text((8, y + 9), label, fill="white")
        draw.text((8, y + 24), key, fill="#cccccc")
        combinations = ((old, 0.76, TEAM["red"]), (new, 1.0, TEAM["red"]),
                        (old, 0.76, TEAM["blue"]), (new, 1.0, TEAM["blue"]))
        for col, (root, strength, team) in enumerate(combinations):
            image = tinted(root, group, key, strength, team)
            sheet.paste(image, (label_w + col * TILE[0], y + 22))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"Saved {args.out} ({sheet.width}x{sheet.height}; 1:1 0.90-world-scale sample)")


if __name__ == "__main__":
    main()
