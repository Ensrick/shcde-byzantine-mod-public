"""Metrics and review sheets from review_helmet_metal.py's renders (system Python: Pillow, NumPy).

    py -3 art/hoplite/gear/compose_helmet_review.py [--work DIR] [--review DIR] [--rows current sol_h07 metal]

Writes into --review: helmet_metal_native_1x.png (every facing, one image pixel per sprite pixel),
helmet_metal_native_4x.png (the head at 4x nearest), helmet_metal_close.png (the close renders),
helmet_metal_mapping_uv_vs_box.png, metrics.json. A pixel is blown at 250 or more in any channel
(art/vanguard/gear/NOTES.md); the helmet-iron region is the mask render (only the helmet, mail transparent).
"""

import argparse
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BACKDROP = (110, 104, 88)
LUMA = np.array([0.2126, 0.7152, 0.0722])


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--work", type=Path, default=HERE / "_work" / "helmet_metal")
    p.add_argument("--review", type=Path, default=HERE.parent / "review" / "helmet_metal_2026-09-29")
    p.add_argument("--rows", nargs="*", default=["current", "sol_h07", "metal"])
    p.add_argument("--labels", nargs="*", default=["current (0.70 / 0.48, iron_dark)", "Sol H-07 (0.90 / 0.30, colour x4.2)",
                                                   "new: Metal009 brushed steel (0.90 / map ~0.30)"])
    return p.parse_args()


def load(path):
    return np.array(Image.open(path).convert("RGBA"))


def blown(img):
    return (img[..., 3] > 0) & (img[..., :3].max(axis=2) >= 250)


def largest_cluster(mask):
    """Size of the largest 4-connected run of true pixels and its box [x0, y0, x1, y1]."""
    seen = np.zeros(mask.shape, dtype=bool)
    best, box = 0, None
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            seen[y0, x0] = True
            continue
        q, size = deque([(y0, x0)]), 0
        seen[y0, x0] = True
        bx = [x0, y0, x0, y0]
        while q:
            y, x = q.popleft()
            size += 1
            bx = [min(bx[0], x), min(bx[1], y), max(bx[2], x), max(bx[3], y)]
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if size > best:
            best, box = size, [int(v) for v in bx]
    return best, box


def dilate(mask, r=1):
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
    return out


def over(img, backdrop):
    a = img[..., 3:4].astype(np.float32) / 255.0
    rgb = img[..., :3].astype(np.float32) * a + np.array(backdrop, dtype=np.float32) * (1.0 - a)
    return rgb.round().astype(np.uint8)


def label(draw, xy, text, size=13):
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:
        font = ImageFont.load_default()
    draw.text(xy, text, fill=(240, 236, 226), font=font)


def main():
    args = parse()
    man = json.loads((args.work / "manifest.json").read_text(encoding="utf-8"))
    args.review.mkdir(parents=True, exist_ok=True)
    block, phase = man["block"], man["phase"]
    facings = sorted(int(f) for f in man["variants"]["current"]["frames"])
    masks = {f: load(args.work / "mask" / f"{block}_p{phase:02d}_f{f}_iron.png")[..., 3] >= 128 for f in facings}
    frames = {v: {f: load(args.work / v / man["variants"][v]["frames"][str(f)]) for f in facings} for v in man["variants"]}

    metrics = {"source": {k: man[k] for k in ("base", "base_sha256", "config", "config_sha256", "block", "phase",
                                                "lighting", "render", "helmet")},
               "rule": "blown = alpha > 0 and any channel >= 250; helmet-iron region = the mask render (alpha >= 128); "
                       "luma = 0.2126 R + 0.7152 G + 0.0722 B on the 8-bit sRGB values",
               "variants": {}}
    for v, rec in man["variants"].items():
        per, tot_blown, tot_iron_blown, biggest, biggest_iron = {}, 0, 0, 0, 0
        lumas = []
        changed_outside, alpha_same = 0, True
        for f in facings:
            img, cur, m = frames[v][f], frames["current"][f], masks[f]
            b = blown(img)
            iron = m & (img[..., 3] > 0)
            l = (img[..., :3][iron].astype(np.float64) @ LUMA)
            lumas.append(l)
            d = np.abs(img[..., :3].astype(int) - cur[..., :3].astype(int)).max(axis=2) > 2
            outside = int((d & ~dilate(m, 2)).sum())
            changed_outside += outside
            alpha_same &= bool(np.array_equal(img[..., 3], cur[..., 3]))
            cl, box = largest_cluster(b)
            cli, box_i = largest_cluster(b & m)
            per[str(f)] = {"blown": int(b.sum()), "blown_in_helmet_iron": int((b & m).sum()),
                           "largest_cluster": cl, "largest_cluster_box": box,
                           "largest_cluster_in_helmet_iron": cli, "largest_cluster_in_helmet_iron_box": box_i,
                           "helmet_iron_px": int(iron.sum()), "luma_median": round(float(np.median(l)), 1) if l.size else None,
                           "luma_p90": round(float(np.percentile(l, 90)), 1) if l.size else None,
                           "changed_rgb_outside_helmet": outside}
            tot_blown += int(b.sum())
            tot_iron_blown += int((b & m).sum())
            biggest = max(biggest, cl)
            biggest_iron = max(biggest_iron, cli)
        allv = np.concatenate(lumas)
        metrics["variants"][v] = {"material": rec["material"], "frames": per,
                                  "blown_total": tot_blown, "blown_in_helmet_iron_total": tot_iron_blown,
                                  "largest_cluster": biggest, "largest_cluster_in_helmet_iron": biggest_iron,
                                  "luma_median_all": round(float(np.median(allv)), 1),
                                  "luma_p90_all": round(float(np.percentile(allv, 90)), 1),
                                  "changed_rgb_outside_helmet_total": changed_outside,
                                  "alpha_identical_to_current": alpha_same, "render_seconds": rec.get("seconds")}
    (args.review / "metrics.json").write_text(json.dumps(metrics, indent=1), encoding="utf-8")

    rows = [r for r in args.rows if r in man["variants"]]
    labels = dict(zip(args.rows, args.labels))

    # 1x sheet: every facing, cropped to the union of the sprites' alpha boxes
    alpha_any = np.zeros(frames["current"][facings[0]].shape[:2], dtype=bool)
    for v in rows:
        for f in facings:
            alpha_any |= frames[v][f][..., 3] > 0
    ys, xs = np.nonzero(alpha_any)
    y0, y1, x0, x1 = max(ys.min() - 4, 0), ys.max() + 5, max(xs.min() - 4, 0), xs.max() + 5
    cw, ch = x1 - x0, y1 - y0
    left, top = 250, 22
    sheet = Image.new("RGB", (left + cw * len(facings), top + ch * len(rows)), BACKDROP)
    draw = ImageDraw.Draw(sheet)
    for j, f in enumerate(facings):
        label(draw, (left + j * cw + 4, 4), f"facing {f}")
    for i, v in enumerate(rows):
        label(draw, (6, top + i * ch + 6), labels.get(v, v))
        for j, f in enumerate(facings):
            crop = over(frames[v][f][y0:y1, x0:x1], BACKDROP)
            sheet.paste(Image.fromarray(crop), (left + j * cw, top + i * ch))
    sheet.save(args.review / "helmet_metal_native_1x.png")

    # 4x sheet: the head, nearest neighbour, facings 1 3 5 7
    head_any = np.zeros_like(alpha_any)
    for f in facings:
        head_any |= masks[f]
    ys, xs = np.nonzero(head_any)
    hy0, hy1, hx0, hx1 = max(ys.min() - 10, 0), ys.max() + 14, max(xs.min() - 14, 0), xs.max() + 15
    hw, hh = (hx1 - hx0) * 4, (hy1 - hy0) * 4
    show = [f for f in (1, 3, 5, 7) if f in facings]
    sheet = Image.new("RGB", (left + hw * len(show), top + hh * len(rows)), BACKDROP)
    draw = ImageDraw.Draw(sheet)
    for j, f in enumerate(show):
        label(draw, (left + j * hw + 4, 4), f"facing {f}, 4x nearest")
    for i, v in enumerate(rows):
        label(draw, (6, top + i * hh + 6), labels.get(v, v))
        m = metrics["variants"][v]
        label(draw, (6, top + i * hh + 26), f"helmet blown {m['blown_in_helmet_iron_total']} px in {len(facings)} views, largest {m['largest_cluster_in_helmet_iron']}")
        label(draw, (6, top + i * hh + 44), f"helmet luma median {m['luma_median_all']}, p90 {m['luma_p90_all']}")
        for j, f in enumerate(show):
            crop = Image.fromarray(over(frames[v][f][hy0:hy1, hx0:hx1], BACKDROP)).resize((hw, hh), Image.NEAREST)
            sheet.paste(crop, (left + j * hw, top + i * hh))
    sheet.save(args.review / "helmet_metal_native_4x.png")

    # close renders
    close_f = [int(k) for k in man["variants"][rows[0]]["close"]]
    tiles = {v: {f: load(args.work / v / man["variants"][v]["close"][str(f)]["file"]) for f in close_f} for v in rows}
    size = next(iter(next(iter(tiles.values())).values())).shape[0]
    half = size // 2
    sheet = Image.new("RGB", (left // 2 + half * len(rows), (top + half) * len(close_f)), BACKDROP)
    draw = ImageDraw.Draw(sheet)
    for i, f in enumerate(close_f):
        label(draw, (6, i * (top + half) + 6), f"facing {f}")
        for j, v in enumerate(rows):
            tile = Image.fromarray(over(tiles[v][f], BACKDROP)).resize((half, half), Image.LANCZOS)
            sheet.paste(tile, (left // 2 + j * half, i * (top + half) + top))
            label(draw, (left // 2 + j * half + 4, i * (top + half) + 4), labels.get(v, v))
    sheet.save(args.review / "helmet_metal_close.png")

    if "metal_uv" in man["variants"] and "metal" in man["variants"]:
        pair = ["metal", "metal_uv"]
        f = close_f[0]
        sheet = Image.new("RGB", (half * 2, top + half), BACKDROP)
        draw = ImageDraw.Draw(sheet)
        for j, v in enumerate(pair):
            t = load(args.work / v / man["variants"][v]["close"][str(f)]["file"])
            sheet.paste(Image.fromarray(over(t, BACKDROP)).resize((half, half), Image.LANCZOS), (j * half, top))
            label(draw, (j * half + 4, 4), "A: box mapped (object axes)" if v == "metal" else "B: the mesh UVs (loft wrap)")
        sheet.save(args.review / "helmet_metal_mapping_uv_vs_box.png")

    for v, m in metrics["variants"].items():
        print(f"{v:12s} helmet blown {m['blown_in_helmet_iron_total']:4d} largest {m['largest_cluster_in_helmet_iron']:3d} | "
              f"frame blown {m['blown_total']:4d} largest {m['largest_cluster']:3d} | "
              f"luma median {m['luma_median_all']:6.1f} p90 {m['luma_p90_all']:6.1f} | changed outside {m['changed_rgb_outside_helmet_total']:5d} "
              f"alpha same {m['alpha_identical_to_current']}")
        per = m["frames"]
        print("             per facing helmet blown:", {f: p["blown_in_helmet_iron"] for f, p in per.items()},
              "| biggest frame cluster box:", max(per.values(), key=lambda p: p["largest_cluster"])["largest_cluster_box"])


if __name__ == "__main__":
    main()
