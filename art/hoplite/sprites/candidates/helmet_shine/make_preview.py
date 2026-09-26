"""Compare exact native-size Hoplite helmet sprite frames and verify isolation."""

import json
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
FACES = (1, 3, 5, 7)
GROUP = Path("lighting/hoplite-b")
KEY = "idle_p01_f{}"
SOURCE_CROP = (115, 75, 270, 270)


def checker(w, h):
    out = Image.new("RGB", (w, h), (194, 195, 199))
    draw = ImageDraw.Draw(out)
    for y in range(0, h, 12):
        for x in range(0, w, 12):
            if (x // 12 + y // 12) % 2:
                draw.rectangle((x, y, x + 11, y + 11), fill=(229, 230, 233))
    return out


def open_frame(variant, face, mask=False):
    suffix = "_m" if mask else ""
    return Image.open(OUT / variant / "frames" / GROUP / f"{KEY.format(face)}{suffix}.png").convert("RGBA")


def pasted(frame, crop):
    rgba = frame.crop(crop)
    bg = checker(*rgba.size)
    bg.paste(rgba, mask=rgba.getchannel("A"))
    return bg


baseline = [open_frame("baseline", f) for f in FACES]
candidate = [open_frame("candidate", f) for f in FACES]
manifest_a = json.loads((OUT / "baseline" / "raw" / GROUP / "frames.json").read_text(encoding="utf-8"))
manifest_b = json.loads((OUT / "candidate" / "raw" / GROUP / "frames.json").read_text(encoding="utf-8"))
assert manifest_a["base_sha256"] == manifest_b["base_sha256"]
assert manifest_a["base_sha256"] == hashlib.sha256(Path(manifest_a["base"]).read_bytes()).hexdigest()
assert manifest_a["lighting"] == manifest_b["lighting"]
assert manifest_a["camera"] == manifest_b["camera"]
assert manifest_a["readability"] == manifest_b["readability"]
assert not manifest_a["render_material_overrides"]
assert len(manifest_b["render_material_overrides"]) == 1
assert manifest_b["render_material_overrides"][0]["kind"] == "helmet_material_only"
for face, a, b in zip(FACES, baseline, candidate):
    assert np.array_equal(np.asarray(a.getchannel("A")), np.asarray(b.getchannel("A"))), f"alpha changed f{face}"
    assert np.array_equal(np.asarray(open_frame("baseline", face, True)),
                          np.asarray(open_frame("candidate", face, True))), f"team/shadow mask changed f{face}"
    ar = np.asarray(a, dtype=np.int16)
    br = np.asarray(b, dtype=np.int16)
    changed = np.max(np.abs(ar[:, :, :3] - br[:, :, :3]), axis=2)
    count = int(np.count_nonzero(changed > 2))
    assert count > 0, f"no visible material difference f{face}"
    outside_helmet = np.ones(changed.shape, dtype=bool)
    outside_helmet[145:178, 170:210] = False
    assert not np.any(changed[outside_helmet] > 2), f"non-helmet region changed f{face}"
    shadow_a = np.load(OUT / "baseline" / "raw" / GROUP / f"{KEY.format(face)}.shadow.npz")
    shadow_b = np.load(OUT / "candidate" / "raw" / GROUP / f"{KEY.format(face)}.shadow.npz")
    assert all(np.array_equal(shadow_a[k], shadow_b[k]) for k in shadow_a.files), f"shadow geometry changed f{face}"
    print(f"f{face}: {count} pixels >2 RGB levels changed, max={changed.max()}")

for face in FACES:
    key = KEY.format(face)
    ar = next(rec for rec in manifest_a["frames"] if rec["key"] == key)
    br = next(rec for rec in manifest_b["frames"] if rec["key"] == key)
    assert ar["bounds_px"] == br["bounds_px"], f"geometry bounds changed f{face}"
    assert ar["helmet_top_above_pivot_px"] == br["helmet_top_above_pivot_px"], f"helmet geometry changed f{face}"

cell_w, cell_h = SOURCE_CROP[2] - SOURCE_CROP[0], SOURCE_CROP[3] - SOURCE_CROP[1]
pad, label_h = 12, 24
width = 4 * (cell_w + pad) + pad
height = 2 * (cell_h + label_h + pad) + pad
sheet = Image.new("RGB", (width, height), (43, 47, 51))
d = ImageDraw.Draw(sheet)
for row, (name, frames) in enumerate((("Current", baseline), ("Shinier", candidate))):
    for col, (face, frame) in enumerate(zip(FACES, frames)):
        x, y = pad + col * (cell_w + pad), pad + row * (cell_h + label_h + pad)
        d.text((x, y), f"{name}  facing {face}", fill=(245, 245, 245))
        sheet.paste(pasted(frame, SOURCE_CROP), (x, y + label_h))
preview = HERE / "helmet_shine_native_four_facings.png"
sheet.save(preview)

# Nearest-neighbour enlargement exists solely for judging the metal highlight.
# The four-facing sheet above remains exactly one output pixel per native sprite pixel.
detail_face = 3
detail_crop = (154, 135, 218, 201)
zoom = 5
detail_w = (detail_crop[2] - detail_crop[0]) * zoom
detail_h = (detail_crop[3] - detail_crop[1]) * zoom
detail = Image.new("RGB", (2 * detail_w + 3 * pad, detail_h + label_h + 2 * pad), (43, 47, 51))
d = ImageDraw.Draw(detail)
for col, (name, frame) in enumerate((("Current", baseline[1]), ("Shinier", candidate[1]))):
    x = pad + col * (detail_w + pad)
    d.text((x, pad), f"{name} helmet, nearest 5x", fill=(245, 245, 245))
    crop = pasted(frame, detail_crop).resize((detail_w, detail_h), Image.Resampling.NEAREST)
    detail.paste(crop, (x, pad + label_h))
detail_path = HERE / "helmet_shine_detail_nearest_5x.png"
detail.save(detail_path)
print(preview)
print(detail_path)
