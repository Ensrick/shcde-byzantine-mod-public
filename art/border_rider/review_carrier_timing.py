"""Inspect the Border Rider's two layers in the combinations the carrier can draw.

This uses already-rendered private source PNGs. It does not start Blender or the
game, write to the installation, or replace the staged atlas. Output is ignored
scratch art under ``_work/cadence``. Each image stays at the game's 1:1 sprite
scale; the matte and labels sit outside the source pixels.
"""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

import review_private_atlas as art

HERE = Path(__file__).resolve().parent
OUT = HERE / "_work" / "cadence"
CANVAS = 256
LABEL = 24
MATTE = (128, 112, 80, 255)
SHOT_PHASES = (0, 7, 15, 20, 21, 27, 31)
STANDING_HORSE_PHASES = (0, 4, 8, 12, 16, 20, 24, 28)
MOVING_HORSE_UPDATES = (0, 1, 8, 9, 16, 17, 24, 25)
IDLE_TABLE = ([1] * 29 + list(range(2, 22)) + [20, 19, 19]
              + list(range(20, 25)) + [24, 24] + list(range(23, 11, -1)))
assert len(IDLE_TABLE) == 71


def tile(horse, rider):
    assert horse.size == rider.size == (CANVAS, CANVAS)
    painted = Image.alpha_composite(horse, rider)
    matte = Image.new("RGBA", (CANVAS, CANVAS), MATTE)
    matte.alpha_composite(painted)
    return matte


def sheet(rows, cols, filename, font):
    width, height = cols * CANVAS, rows * (CANVAS + LABEL)
    canvas = Image.new("RGBA", (width, height), (28, 28, 30, 255))
    return canvas, ImageDraw.Draw(canvas), OUT / filename


def paste(canvas, draw, row, col, horse, rider, label, font, pivot):
    x, y = col * CANVAS, row * (CANVAS + LABEL)
    canvas.alpha_composite(tile(horse, rider), (x, y + LABEL))
    draw.text((x + 4, y + 4), label, fill="white", font=font)
    draw.line((x + pivot[0] - 4, y + LABEL + pivot[1],
               x + pivot[0] + 4, y + LABEL + pivot[1]),
              fill=(25, 24, 21, 255))


def ride(font, pivot):
    """32 ordered horse updates per facing; rider stays at the current primary slot."""
    paths = []
    for first in (0, 2, 4, 6):
        canvas, draw, path = sheet(8, 8, f"ride_faces_{first}_{first + 1}.png", font)
        for local_face, face in enumerate((first, first + 1)):
            for update in range(32):
                phase, alternate = divmod(update, 2)
                horse, rider = art.sequence_pair("ride", update, face)
                assert rider.tobytes() == art.frame("rider", "ride", phase, face).tobytes()
                paste(canvas, draw, local_face * 4 + update // 8, update % 8,
                      horse, rider, f"face {face} phase {phase + 1}{'x' if alternate else ''}",
                      font, pivot)
        canvas.save(path, compress_level=4)
        paths.append(path)
    return paths


def shots(font, pivot, moving):
    """Asynchronous horse pose (rows) against seven representative rider shot poses."""
    horse_samples = MOVING_HORSE_UPDATES if moving else STANDING_HORSE_PHASES
    label = "moving" if moving else "standing"
    paths = []
    for face in range(8):
        canvas, draw, path = sheet(len(horse_samples), len(SHOT_PHASES),
                                   f"{label}_shot_face_{face}.png", font)
        for row, h in enumerate(horse_samples):
            if moving:
                phase, alternate = divmod(h, 2)
                horse = art.frame("horse", "moving_shot", phase, face, bool(alternate))
            else:
                horse = art.frame("horse", "standing_shot", h, face)
            for col, shot in enumerate(SHOT_PHASES):
                rider = art.frame("rider", "shot", shot, face)
                paste(canvas, draw, row, col, horse, rider,
                      f"horse {h + 1} / shot {shot + 1}", font, pivot)
        canvas.save(path, compress_level=4)
        paths.append(path)
    return paths


def jump_metric(a, b):
    box_a, box_b = a.getchannel("A").getbbox(), b.getchannel("A").getbbox()
    assert box_a and box_b
    box = (min(box_a[0], box_b[0]), min(box_a[1], box_b[1]),
           max(box_a[2], box_b[2]), max(box_a[3], box_b[3]))
    rgb_a = Image.new("RGB", a.size, MATTE[:3])
    rgb_b = rgb_a.copy()
    rgb_a.paste(a.convert("RGB"), mask=a.getchannel("A"))
    rgb_b.paste(b.convert("RGB"), mask=b.getchannel("A"))
    diff = ImageChops.difference(rgb_a.crop(box), rgb_b.crop(box))
    alpha_diff = ImageChops.difference(a.getchannel("A"), b.getchannel("A")).crop(box)
    changed = sum(alpha_diff.histogram()[1:])
    return round(sum(ImageStat.Stat(diff).mean) / 3.0, 3), \
        round(changed / (diff.width * diff.height), 4)


def idle_metrics(font, pivot):
    """Score both native idle timing and the standing-shot horse's 32-phase loop."""
    rows = []
    horse_rows = []
    for face in range(8):
        frames = {}
        for phase in set(IDLE_TABLE):
            horse = art.frame("horse", "idle", phase - 1, face)
            rider = art.frame("rider", "idle", phase - 1, face)
            frames[phase] = Image.alpha_composite(horse, rider)
        transitions = list(zip(IDLE_TABLE, IDLE_TABLE[1:] + IDLE_TABLE[:1]))
        for step, (p0, p1) in enumerate(transitions):
            if p0 == p1:
                continue
            colour, alpha = jump_metric(frames[p0], frames[p1])
            rows.append({"facing": face, "entry": step + 1, "from": p0, "to": p1,
                         "colour_jump": colour, "changed_alpha_fraction": alpha})
        horse_frames = [art.frame("horse", "standing_shot", p, face) for p in range(32)]
        for p in range(32):
            colour, alpha = jump_metric(horse_frames[p], horse_frames[(p + 1) % 32])
            horse_rows.append({"facing": face, "from": p + 1, "to": (p + 1) % 32 + 1,
                               "colour_jump": colour, "changed_alpha_fraction": alpha})
    destination = OUT / "idle_transition_metrics.json"
    destination.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    horse_path = OUT / "standing_horse_transition_metrics.json"
    horse_path.write_text(json.dumps(horse_rows, indent=2) + "\n", encoding="utf-8")
    hotspot, draw, hotspot_path = sheet(8, 6, "idle_phases_12_17.png", font)
    for face in range(8):
        for col, phase in enumerate(range(12, 18)):
            paste(hotspot, draw, face, col,
                  art.frame("horse", "idle", phase - 1, face),
                  art.frame("rider", "idle", phase - 1, face),
                  f"face {face} phase {phase}", font, pivot)
    hotspot.save(hotspot_path, compress_level=4)
    for row in sorted(rows, key=lambda r: r["colour_jump"], reverse=True)[:12]:
        print(row)
    print("standing horse worst:")
    for row in sorted(horse_rows, key=lambda r: r["colour_jump"], reverse=True)[:8]:
        print(row)
    return [destination, horse_path, hotspot_path]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--block", choices=("ride", "standing", "moving", "idle", "all"), default="all")
    args = parser.parse_args()
    modes = json.loads(art.ATLAS.read_text(encoding="utf-8"))["render_modes"]
    assert modes["mounted"]["canvas_px"] == modes["idle"]["canvas_px"] == [CANVAS, CANVAS]
    assert modes["mounted"]["ground_pivot_px_top_left"] == modes["idle"]["ground_pivot_px_top_left"]
    pivot = modes["mounted"]["ground_pivot_px_top_left"]
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    OUT.mkdir(parents=True, exist_ok=True)
    paths = []
    if args.block in ("ride", "all"):
        paths.extend(ride(font, pivot))
    if args.block in ("standing", "all"):
        paths.extend(shots(font, pivot, moving=False))
    if args.block in ("moving", "all"):
        paths.extend(shots(font, pivot, moving=True))
    if args.block in ("idle", "all"):
        paths.extend(idle_metrics(font, pivot))
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
