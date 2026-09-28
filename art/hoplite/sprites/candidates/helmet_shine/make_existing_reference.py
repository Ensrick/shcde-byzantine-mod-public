"""Compare the already-rendered dark Hoplite against Vanguard at native size."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
VG = ROOT / "art/vanguard/_work/metal_check"
OLD = HERE / "out"
FACES = (1, 3, 5, 7)
CROP = (115, 75, 270, 270)
PAD = 10
LABEL = 22


def load(path):
    return Image.open(path).convert("RGBA")


def checker(size):
    image = Image.new("RGB", size, (191, 192, 195))
    draw = ImageDraw.Draw(image)
    for y in range(0, size[1], 12):
        for x in range(0, size[0], 12):
            if (x // 12 + y // 12) % 2:
                draw.rectangle((x, y, x + 11, y + 11), fill=(226, 227, 230))
    return image


rows = {
    "Hoplite current": [load(OLD / "baseline/frames/lighting/hoplite-b" / f"idle_p01_f{f}.png") for f in FACES],
    "Old subtle candidate": [load(OLD / "candidate/frames/lighting/hoplite-b" / f"idle_p01_f{f}.png") for f in FACES],
    "Vanguard steel": [load(VG / f"cycles_idle_f{f}_after.png") for f in FACES],
}
width, height = CROP[2] - CROP[0], CROP[3] - CROP[1]
sheet = Image.new("RGB", (4 * (width + PAD) + PAD, 3 * (height + LABEL + PAD) + PAD), (41, 45, 50))
draw = ImageDraw.Draw(sheet)
metrics = {}
for face_i, face in enumerate(FACES):
    old = np.asarray(rows["Hoplite current"][face_i], dtype=np.int16)
    subtle = np.asarray(rows["Old subtle candidate"][face_i], dtype=np.int16)
    iron_pixels = np.max(np.abs(old[:, :, :3] - subtle[:, :, :3]), axis=2) > 2
    assert iron_pixels.sum() >= 20
    vgmask = np.asarray(load(VG / f"mask_idle_f{face}.png"))
    vghelmet = (vgmask[:, :, 0] > 200) & (vgmask[:, :, 1] < 50) & (vgmask[:, :, 2] < 50)
    for label, mask in (("Hoplite current", iron_pixels), ("Old subtle candidate", iron_pixels),
                        ("Vanguard steel", vghelmet)):
        rgb = np.asarray(rows[label][face_i])[:, :, :3][mask]
        luma = rgb @ np.array([0.2126, 0.7152, 0.0722])
        metrics[f"{label} f{face}"] = {
            "pixels": int(len(luma)), "median_luma": round(float(np.median(luma)), 1),
            "p90_luma": round(float(np.percentile(luma, 90)), 1),
            "blown_250": int(np.count_nonzero((rgb >= 250).any(axis=1))),
        }
for row_i, (name, images) in enumerate(rows.items()):
    for face_i, (face, frame) in enumerate(zip(FACES, images)):
        x = PAD + face_i * (width + PAD)
        y = PAD + row_i * (height + LABEL + PAD)
        draw.text((x, y), f"{name}, facing {face}", fill=(240, 241, 242))
        crop = frame.crop(CROP)
        bg = checker((width, height))
        bg.paste(crop, mask=crop.getchannel("A"))
        sheet.paste(bg, (x, y + LABEL))
path = HERE / "helmet_current_vs_vanguard_native.png"
sheet.save(path)
(HERE / "helmet_current_vs_vanguard_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
print(path)
print("median luma by row", {name: float(np.median([m["median_luma"] for key, m in metrics.items() if key.startswith(name)])) for name in rows})
