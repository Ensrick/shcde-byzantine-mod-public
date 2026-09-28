"""Native-pixel comparison and numerical audit of the Hoplite helmet sweep."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = HERE / "out"
FACES = range(8)
CROP = (120, 75, 270, 270)
VARIANTS = ("baseline", "steel_24", "steel_30", "steel_42")
VANGUARD = ROOT / "art/vanguard/_work/metal_check"


def frame(name, face):
    path = OUT / name / "frames/alert_private" / f"alert_private_p01_f{face}.png"
    return np.asarray(Image.open(path).convert("RGBA"))


def checker(size):
    bg = Image.new("RGB", size, (191, 193, 197))
    d = ImageDraw.Draw(bg)
    for y in range(0, size[1], 12):
        for x in range(0, size[0], 12):
            if (x // 12 + y // 12) % 2:
                d.rectangle((x, y, x + 11, y + 11), fill=(226, 227, 229))
    return bg


def clip_stats(pixels, mask):
    rgb = pixels[:, :, :3].astype(np.float64)
    sample = rgb[mask]
    assert len(sample) > 0
    luma = sample @ np.array([0.2126, 0.7152, 0.0722])
    blown = mask & (pixels[:, :, :3] >= 250).any(axis=2)
    return {
        "n": int(len(sample)),
        "median_luma": round(float(np.median(luma)), 2),
        "p90_luma": round(float(np.percentile(luma, 90)), 2),
        "p99_luma": round(float(np.percentile(luma, 99)), 2),
        "max_channel": int(sample.max()),
        "blown_250": int(np.count_nonzero((sample >= 250).any(axis=1))),
        "largest_blown_cluster": largest_cluster(blown),
    }


def largest_cluster(mask):
    """Largest 8-connected white-glint region in native sprite pixels."""
    seen = np.zeros_like(mask, dtype=bool)
    best = 0
    height, width = mask.shape
    for y, x in zip(*np.where(mask)):
        if seen[y, x]:
            continue
        stack = [(int(y), int(x))]
        seen[y, x] = True
        count = 0
        while stack:
            cy, cx = stack.pop()
            count += 1
            for ny in range(max(0, cy - 1), min(height, cy + 2)):
                for nx in range(max(0, cx - 1), min(width, cx + 2)):
                    if mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        best = max(best, count)
    return best


rows = {name: [frame(name, f) for f in FACES] for name in VARIANTS}
reference = [np.asarray(Image.open(VANGUARD / f"cycles_idle_f{f}_after.png").convert("RGBA")) for f in FACES]
measures = {name: [] for name in (*VARIANTS, "vanguard")}
for f in FACES:
    a, b = rows["baseline"][f], rows["steel_42"][f]
    assert np.array_equal(a[:, :, 3], b[:, :, 3]), f"alpha changed facing {f}"
    for name in ("steel_24", "steel_30", "steel_42"):
        candidate = rows[name][f]
        assert np.array_equal(a[:, :, 3], candidate[:, :, 3]), f"alpha changed {name} facing {f}"
        mask_a = Image.open(OUT / "baseline/raw/alert_private" / f"alert_private_p01_f{f}_raw_m.png")
        mask_b = Image.open(OUT / name / "raw/alert_private" / f"alert_private_p01_f{f}_raw_m.png")
        assert np.array_equal(np.asarray(mask_a), np.asarray(mask_b)), f"team mask changed {name} facing {f}"
    difference = np.max(np.abs(a[:, :, :3].astype(np.int16) - b[:, :, :3].astype(np.int16)), axis=2)
    helmet_mask = difference > 2
    assert int(np.count_nonzero(helmet_mask)) >= 20, f"helmet effect too small facing {f}"
    # Material-only changes must stay in the upper head crop. This is a
    # deliberately wide safe ROI around the helmet, independent of facing.
    outside = np.ones(helmet_mask.shape, dtype=bool)
    outside[129:194, 147:226] = False
    assert not np.any(helmet_mask & outside), f"non-helmet pixels changed facing {f}"
    for name in VARIANTS:
        measures[name].append(clip_stats(rows[name][f], helmet_mask))
    vgmask = np.asarray(Image.open(VANGUARD / f"mask_idle_f{f}.png").convert("RGBA"))
    helmet_vg = (vgmask[:, :, 0] > 200) & (vgmask[:, :, 1] < 50) & (vgmask[:, :, 2] < 50)
    measures["vanguard"].append(clip_stats(reference[f], helmet_vg))

cell_w, cell_h = CROP[2] - CROP[0], CROP[3] - CROP[1]
pad, label_h = 9, 20
sheet = Image.new("RGB", (8 * (cell_w + pad) + pad, (len(VARIANTS) + 1) * (cell_h + label_h + pad) + pad), (42, 46, 51))
d = ImageDraw.Draw(sheet)
for row_i, (name, images) in enumerate((*( (n, rows[n]) for n in VARIANTS), ("Vanguard steel reference", reference))):
    for face, pixels in enumerate(images):
        x = pad + face * (cell_w + pad)
        y = pad + row_i * (cell_h + label_h + pad)
        d.text((x, y), f"{name} f{face}", fill=(245, 245, 245))
        crop = Image.fromarray(pixels).crop(CROP)
        bg = checker((cell_w, cell_h))
        bg.paste(crop, mask=crop.getchannel("A"))
        sheet.paste(bg, (x, y + label_h))
preview = HERE / "helmet_steel_sweep_native_eight_facings.png"
sheet.save(preview)
detail_crop = (150, 126, 227, 199)
zoom = 5
detail_w = (detail_crop[2] - detail_crop[0]) * zoom
detail_h = (detail_crop[3] - detail_crop[1]) * zoom
detail_names = (*VARIANTS, "vanguard")
detail = Image.new("RGB", (len(detail_names) * (detail_w + pad) + pad,
                            2 * (detail_h + label_h + pad) + pad), (42, 46, 51))
detail_draw = ImageDraw.Draw(detail)
for row, face in enumerate((1, 7)):
    for col, name in enumerate(detail_names):
        pixels = reference[face] if name == "vanguard" else rows[name][face]
        crop = Image.fromarray(pixels).crop(detail_crop)
        bg = checker(crop.size)
        bg.paste(crop, mask=crop.getchannel("A"))
        x = pad + col * (detail_w + pad)
        y = pad + row * (detail_h + label_h + pad)
        detail_draw.text((x, y), f"{name} facing {face}, nearest {zoom}x", fill=(245, 245, 245))
        detail.paste(bg.resize((detail_w, detail_h), Image.Resampling.NEAREST), (x, y + label_h))
detail_path = HERE / "helmet_steel_sweep_detail_nearest_5x.png"
detail.save(detail_path)
stats = HERE / "helmet_steel_sweep_metrics.json"
stats.write_text(json.dumps(measures, indent=2) + "\n", encoding="utf-8")
print(preview)
print(detail_path)
print(stats)
for name, per_face in measures.items():
    print(name, "median luma", round(float(np.median([x["median_luma"] for x in per_face])), 1),
          "blown pixels", sum(x["blown_250"] for x in per_face))
