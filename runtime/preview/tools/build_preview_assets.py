"""Repack one unit's sprite atlas into preview pages for the ByzantinePreview plugin.

Input is any atlas in the Hoplite sprite pipeline's format (art/hoplite/sprites/): an index JSON with
`frames: [{name: "body_pikeman-N" or "...-Nx", rect: {x, y, w, h}, pivot: {x, y}, pixelsPerUnit}]`
(rects from the bottom-left, pivots as fractions of the rect), plus the colour atlas and its `_m` mask.

Output, per sprite file (for example body_pikeman), in <out>/<Unit>/<file>/:
  pageN.png, pageN_m.png   pages of at most --page-size px (default 4096) square
  frames.tsv               slot, alt, page, x, y, w, h (bottom-left, in the page), pivot x/y, ppu
  manifest.json            source hashes, counts and settings

The mask's red channel (team colour) is zeroed: the preview shows no team colour. Green (the native
wall and feet cutaway ramp), blue and alpha are copied unchanged. Every crop is checked after packing
by reading it back from its page.

  py -3.13 runtime/preview/tools/build_preview_assets.py --unit Hoplite \
      --index art/hoplite/sprites/index/atlas.json \
      --atlas art/hoplite/sprites/out/atlas/atlas.png --mask art/hoplite/sprites/out/atlas/atlas_m.png
"""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"^(?P<file>[a-z0-9_]+)-(?P<slot>\d+)(?P<alt>x?)$")
GUTTER = 2


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def load_frames(index_path):
    doc = json.loads(Path(index_path).read_text(encoding="utf-8"))
    default_ppu = float(doc.get("pixelsPerUnit", 64))
    frames = []
    for f in doc["frames"]:
        m = NAME.match(f["name"])
        if not m:
            raise SystemExit(f"unexpected frame name {f['name']!r}")
        r, p = f["rect"], f["pivot"]
        frames.append({
            "file": m["file"], "slot": int(m["slot"]), "alt": m["alt"] == "x",
            "x": int(r["x"]), "y": int(r["y"]), "w": int(r["w"]), "h": int(r["h"]),
            "px": float(p["x"]), "py": float(p["y"]),
            "ppu": float(f.get("pixelsPerUnit", default_ppu)),
        })
    return frames


def shelf_pack(frames, size):
    """Place frames tallest first on shelves; returns (page, x, y_top) per frame, top-left origin."""
    order = sorted(range(len(frames)), key=lambda i: (-frames[i]["h"], -frames[i]["w"], i))
    placed = {}
    page, x, y, shelf_h = 0, 0, 0, 0
    for i in order:
        w, h = frames[i]["w"], frames[i]["h"]
        if w + GUTTER > size or h + GUTTER > size:
            raise SystemExit(f"frame {frames[i]['file']}-{frames[i]['slot']} ({w}x{h}) exceeds the page")
        if x + w + GUTTER > size:
            x, y, shelf_h = 0, y + shelf_h, 0
        if y + h + GUTTER > size:
            page, x, y, shelf_h = page + 1, 0, 0, 0
        placed[i] = (page, x, y)
        x += w + GUTTER
        shelf_h = max(shelf_h, h + GUTTER)
    return placed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unit", required=True, help="preview unit name, for example Hoplite")
    ap.add_argument("--index", required=True)
    ap.add_argument("--atlas", required=True)
    ap.add_argument("--mask", required=True)
    ap.add_argument("--out", default=str(HERE.parent / "out" / "units"))
    ap.add_argument("--page-size", type=int, default=4096)
    args = ap.parse_args()

    frames = load_frames(args.index)
    colour = np.asarray(Image.open(args.atlas).convert("RGBA"))
    mask = np.asarray(Image.open(args.mask).convert("RGBA"))
    if colour.shape != mask.shape:
        raise SystemExit("colour and mask atlas sizes differ")
    atlas_h = colour.shape[0]

    by_file = defaultdict(list)
    for f in frames:
        by_file[f["file"]].append(f)
    for file_name, group in sorted(by_file.items()):
        seen = set()
        for f in group:
            key = (f["slot"], f["alt"])
            if key in seen:
                raise SystemExit(f"duplicate frame {file_name}-{f['slot']}{'x' if f['alt'] else ''}")
            seen.add(key)
        placed = shelf_pack(group, args.page_size)
        pages = max(p for p, _, _ in placed.values()) + 1
        # Each page is only as tall as its content, rounded up to a multiple of 4.
        page_h = [0] * pages
        for i, (p, x, y) in placed.items():
            page_h[p] = max(page_h[p], y + group[i]["h"])
        page_h = [min(args.page_size, (h + 3) // 4 * 4) for h in page_h]
        page_colour = [np.zeros((h, args.page_size, 4), np.uint8) for h in page_h]
        page_mask = [np.zeros((h, args.page_size, 4), np.uint8) for h in page_h]
        rows = []
        for i, f in enumerate(group):
            top = atlas_h - (f["y"] + f["h"])            # source rect, top-left origin
            c = colour[top:top + f["h"], f["x"]:f["x"] + f["w"]]
            m = mask[top:top + f["h"], f["x"]:f["x"] + f["w"]].copy()
            m[:, :, 0] = 0                                # no team colour in the preview
            p, x, y = placed[i]
            page_colour[p][y:y + f["h"], x:x + f["w"]] = c
            page_mask[p][y:y + f["h"], x:x + f["w"]] = m
            rows.append((f["slot"], int(f["alt"]), p, x, page_h[p] - (y + f["h"]), f["w"], f["h"],
                         f["px"], f["py"], f["ppu"], y))
        out = Path(args.out) / args.unit / file_name
        out.mkdir(parents=True, exist_ok=True)
        for p in range(pages):
            Image.fromarray(page_colour[p], "RGBA").save(out / f"page{p}.png", optimize=False)
            Image.fromarray(page_mask[p], "RGBA").save(out / f"page{p}_m.png", optimize=False)
        # Read every crop back from the saved pages and compare with the source.
        saved_c = [np.asarray(Image.open(out / f"page{p}.png").convert("RGBA")) for p in range(pages)]
        saved_m = [np.asarray(Image.open(out / f"page{p}_m.png").convert("RGBA")) for p in range(pages)]
        for i, f in enumerate(group):
            slot, alt, p, x, y_bl, w, h, _, _, _, y_top = rows[i]
            top = atlas_h - (f["y"] + f["h"])
            src_m = mask[top:top + h, f["x"]:f["x"] + w].copy()
            src_m[:, :, 0] = 0
            if not (np.array_equal(saved_c[p][y_top:y_top + h, x:x + w], colour[top:top + h, f["x"]:f["x"] + w])
                    and np.array_equal(saved_m[p][y_top:y_top + h, x:x + w], src_m)):
                raise SystemExit(f"round trip failed for {file_name}-{slot}{'x' if alt else ''}")
        rows.sort(key=lambda r: (r[0], r[1]))
        with open(out / "frames.tsv", "w", encoding="utf-8", newline="\n") as fh:
            fh.write("slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n")
            for slot, alt, p, x, y_bl, w, h, px, py, ppu, _ in rows:
                fh.write(f"{slot}\t{alt}\t{p}\t{x}\t{y_bl}\t{w}\t{h}\t{px:.9g}\t{py:.9g}\t{ppu:g}\n")
        manifest = {
            "schema": "byzantine_preview_assets/1",
            "unit": args.unit, "file": file_name,
            "frames": len(group), "normal": sum(1 for f in group if not f["alt"]),
            "alternate": sum(1 for f in group if f["alt"]),
            "pages": [{"name": f"page{p}.png", "mask": f"page{p}_m.png",
                       "width": args.page_size, "height": page_h[p],
                       "sha256": sha256(out / f"page{p}.png"),
                       "maskSha256": sha256(out / f"page{p}_m.png")} for p in range(pages)],
            "framesSha256": sha256(out / "frames.tsv"),
            "teamColour": "none (mask red zeroed)",
            "source": {"index": str(Path(args.index).resolve()), "indexSha256": sha256(args.index),
                       "atlasSha256": sha256(args.atlas), "maskSha256": sha256(args.mask)},
            "roundTrip": "every crop read back identical",
        }
        (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
        print(f"{args.unit}/{file_name}: {len(group)} frames on {pages} page(s) of width {args.page_size}, "
              f"heights {page_h}; round trip OK")


if __name__ == "__main__":
    main()
