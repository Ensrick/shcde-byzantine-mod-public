"""Repack one unit's sprite atlas into preview pages for the ByzantinePreview plugin.

Input is any atlas in the Hoplite sprite pipeline's format (art/hoplite/sprites/): an index JSON with
`frames: [{name: "body_pikeman-N" or "...-Nx", rect: {x, y, w, h}, pivot: {x, y}, pixelsPerUnit}]`
(rects from the bottom-left, pivots as fractions of the rect), plus the colour atlas and its `_m` mask.

--replace <dir> swaps in revised states: every <dir>/<group>/frames.json written by the pipeline's
finish_sprites.py (full-canvas <key>.png and <key>_m.png per slot). Each frame is cropped to its alpha
and pivoted exactly as pack_sprites.py does, and replaces the atlas frame of the same slot; a slot the
atlas does not have, a different camera, or a frame touching the canvas edge stops the run.

Output, per sprite file (for example body_pikeman), in <out>/<Unit>/<file>/:
  pageN.png, pageN_m.png   pages of at most --page-size px (default 4096) square
  frames.tsv               slot, alt, page, x, y, w, h (bottom-left, in the page), pivot x/y, ppu
  manifest.json            source hashes, counts, replacements and settings
An earlier output folder is first moved to <out>/../old/<Unit>/<file>.bak.v<n>.
After verified replacement, derived old generations are bounded to two copies and 2 GiB per family.

By default the mask's red channel (team colour) is zeroed for the existing preview.
Pass --preserve-team-colour for tracks that need the source mask's red channel.
With that flag, --team-mask-strength can deliberately mute its influence, e.g. 0.76.
Green (the native wall and feet cutaway ramp), blue and alpha are copied unchanged.
--sprite-scale changes only the packed sprites' pixels per unit; it preserves the
source pixels, atlas crops, and ground pivot while changing their game-world size.
Every crop is checked after packing by reading it back from its page.

  py -3.13 runtime/preview/tools/build_preview_assets.py --unit Hoplite \
      --index art/hoplite/sprites/index/atlas.json \
      --atlas art/hoplite/sprites/out/atlas/atlas.png --mask art/hoplite/sprites/out/atlas/atlas_m.png \
      [--replace runtime/preview/out/hoplite_b3/frames]
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image
from storage_retention import confined, preflight, prune_backups, next_backup_version, GIB

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"^(?P<file>[a-z0-9_]+)-(?P<slot>\d+)(?P<alt>x?)$")
GUTTER = 2
CAMERA_KEYS = ("px_per_m", "canvas", "pivot_px_bottom_left")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def slot_key(name):
    m = NAME.match(name)
    if not m:
        raise SystemExit(f"unexpected frame name {name!r}")
    return m["file"], int(m["slot"]), m["alt"] == "x"


def load_atlas_frames(index_path, atlas_path, mask_path):
    """(file, slot, alt) -> frame with its colour and mask crops, from a pipeline atlas and its index."""
    doc = json.loads(Path(index_path).read_text(encoding="utf-8"))
    colour = np.asarray(Image.open(atlas_path).convert("RGBA"))
    mask = np.asarray(Image.open(mask_path).convert("RGBA"))
    if colour.shape != mask.shape:
        raise SystemExit("colour and mask atlas sizes differ")
    atlas_h = colour.shape[0]
    default_ppu = float(doc.get("pixelsPerUnit", 64))
    frames = {}
    for f in doc["frames"]:
        key = slot_key(f["name"])
        if key in frames:
            raise SystemExit(f"duplicate frame {f['name']}")
        r, p = f["rect"], f["pivot"]
        x, y, w, h = int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"])
        top = atlas_h - (y + h)                          # source rect, top-left origin
        frames[key] = {"w": w, "h": h, "px": float(p["x"]), "py": float(p["y"]),
                       "ppu": float(f.get("pixelsPerUnit", default_ppu)), "from": "atlas",
                       "colour": colour[top:top + h, x:x + w].copy(), "mask": mask[top:top + h, x:x + w].copy()}
    return frames, doc.get("camera")


def load_finished_frames(root, camera):
    """(file, slot, alt) -> frame, from finish_sprites.py groups, cropped and pivoted as pack_sprites.py does."""
    frames, groups = {}, []
    for man_path in sorted(Path(root).glob("*/frames.json")):
        group_dir = man_path.parent
        man = json.loads(man_path.read_text(encoding="utf-8"))
        cam = man["camera"]
        if camera is not None and any(cam[k] != camera[k] for k in CAMERA_KEYS):
            raise SystemExit(f"{group_dir.name}: camera {[cam[k] for k in CAMERA_KEYS]} differs from the atlas's "
                             f"{[camera[k] for k in CAMERA_KEYS]}")
        W, H = cam["canvas"]
        px, py = cam["pivot_px_bottom_left"]
        ppu = float(man["atlas_pixels_per_unit"])
        count, sources = 0, {}
        for rec in man["frames"]:
            if not rec.get("slot"):
                continue                                  # lighting and shaft tests have no slot
            key = slot_key(rec["slot"])
            if key in frames:
                raise SystemExit(f"{rec['slot']} is in two replacement groups")
            colour = Image.open(group_dir / rec["image"]).convert("RGBA")
            mask = Image.open(group_dir / rec["mask"]).convert("RGBA")
            if colour.size != (W, H) or mask.size != (W, H):
                raise SystemExit(f"{rec['key']}: image size differs from the canvas {W}x{H}")
            box = colour.getchannel("A").getbbox()
            if not box or box[0] == 0 or box[1] == 0 or box[2] == W or box[3] == H:
                raise SystemExit(f"{rec['key']}: empty or touching the canvas edge ({box})")
            left, top, right, bottom = box
            w, h = right - left, bottom - top
            piv_x, piv_y = px - left, py - (H - bottom)   # pivot in rect pixels, from the bottom-left
            frames[key] = {"w": w, "h": h, "px": piv_x / w, "py": piv_y / h, "ppu": ppu, "from": group_dir.name,
                           "colour": np.asarray(colour.crop(box)).copy(), "mask": np.asarray(mask.crop(box)).copy()}
            src = rec["source"]
            sources[json.dumps(src, sort_keys=True)] = {k: src.get(k) for k in ("source", "action", "sha256", "grip_file")}
            count += 1
        groups.append({"group": group_dir.name, "frames": count, "sources": list(sources.values()),
                       "lightingPreset": man["lighting"]["preset"], "samples": man["render"]["samples"],
                       "shaftScale": (man.get("readability") or {}).get("shaft_scale"),
                       "framesJsonSha256": sha256(man_path)})
    if not groups:
        raise SystemExit(f"no <group>/frames.json under {root}")
    return frames, groups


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


def set_aside(out):
    """Move an earlier output folder to ../old/<Unit>/<file>.bak.v<n> (nothing is deleted)."""
    if not out.exists():
        return None
    old_root = out.parent.parent.parent / "old" / out.parent.name
    confined(out)
    confined(old_root)
    old_root.mkdir(parents=True, exist_ok=True)
    n = next_backup_version(old_root, out.name)
    target = old_root / f"{out.name}.bak.v{n}"
    confined(target)
    out.rename(target)
    return target


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unit", required=True, help="preview unit name, for example Hoplite")
    ap.add_argument("--index", help="base atlas index; with --atlas and --mask, or none of the three")
    ap.add_argument("--atlas")
    ap.add_argument("--mask")
    ap.add_argument("--replace", help="finish_sprites.py output folder whose groups replace atlas slots "
                                      "(without a base atlas: the only frames)")
    ap.add_argument("--max-slot", type=int, help="without a base atlas: the carrier file's highest slot")
    ap.add_argument("--out", default=str(HERE.parent / "out" / "units"))
    ap.add_argument("--page-size", type=int, default=4096)
    ap.add_argument("--preserve-team-colour", action="store_true",
                    help="retain the source mask's red team-colour channel (default: clear it)")
    ap.add_argument("--team-mask-strength", type=float, default=1.0,
                    help="multiply preserved red team mask by this factor in [0, 1] (default: 1)")
    ap.add_argument("--sprite-scale", type=float, default=1.0,
                    help="world-space sprite size relative to source (default: 1; e.g. 0.9 is 10%% smaller without resampling)")
    args = ap.parse_args()
    if not 0.0 <= args.team_mask_strength <= 1.0:
        raise SystemExit("--team-mask-strength must be between 0 and 1")
    if args.team_mask_strength != 1.0 and not args.preserve_team_colour:
        raise SystemExit("--team-mask-strength requires --preserve-team-colour")
    if not 0.0 < args.sprite_scale <= 2.0:
        raise SystemExit("--sprite-scale must be greater than 0 and at most 2")

    base = [args.index, args.atlas, args.mask]
    if any(base) and not all(base):
        raise SystemExit("--index, --atlas and --mask go together")
    if not any(base) and not (args.replace and args.max_slot):
        raise SystemExit("without a base atlas, pass --replace and --max-slot")
    frames, camera = load_atlas_frames(*base) if all(base) else ({}, None)
    replacements = []
    if args.replace:
        new, replacements = load_finished_frames(args.replace, camera)
        if all(base):
            unknown = sorted(f"{k[0]}-{k[1]}{'x' if k[2] else ''}" for k in new if k not in frames)
            if unknown:
                raise SystemExit(f"slots the atlas does not have: {unknown[:10]}")
        else:
            beyond = sorted(f"{k[0]}-{k[1]}" for k in new if k[1] > args.max_slot)
            if beyond:
                raise SystemExit(f"slots past {args.max_slot}: {beyond[:10]}")
        frames.update(new)

    # Account for colour+mask pages, packing slack and a full new generation.
    output = confined(Path(args.out) / args.unit)
    estimate = max(args.page_size ** 2 * 8, sum(f['w'] * f['h'] * 8 for f in frames.values()) * 2)
    preflight(max(0.25, estimate / GIB * 1.25), path=output)

    # Unity Sprite.Create uses pixels per unit for size; the image and normalized
    # pivot remain byte-identical. Point-filtered art stays sharp at a smaller size.
    for frame in frames.values():
        frame["ppu"] /= args.sprite_scale

    by_file = defaultdict(list)
    for (file_name, slot, alt), f in sorted(frames.items()):
        by_file[file_name].append(dict(f, file=file_name, slot=slot, alt=alt))
    for file_name, group in sorted(by_file.items()):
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
        team_pixels = 0
        for i, f in enumerate(group):
            m = f["mask"].copy()
            if not args.preserve_team_colour:
                m[:, :, 0] = 0
            elif args.team_mask_strength != 1.0:
                m[:, :, 0] = np.rint(m[:, :, 0].astype(np.float64) * args.team_mask_strength).astype(np.uint8)
            team_pixels += int(np.count_nonzero(m[:, :, 0]))
            f["mask_out"] = m
            p, x, y = placed[i]
            page_colour[p][y:y + f["h"], x:x + f["w"]] = f["colour"]
            page_mask[p][y:y + f["h"], x:x + f["w"]] = m
            rows.append((f["slot"], int(f["alt"]), p, x, page_h[p] - (y + f["h"]), f["w"], f["h"],
                         f["px"], f["py"], f["ppu"], y))
        out = Path(args.out) / args.unit / file_name
        earlier = set_aside(out)
        out.mkdir(parents=True)
        for p in range(pages):
            Image.fromarray(page_colour[p], "RGBA").save(out / f"page{p}.png", optimize=False)
            Image.fromarray(page_mask[p], "RGBA").save(out / f"page{p}_m.png", optimize=False)
        # Read every crop back from the saved pages and compare with the source.
        saved_c = [np.asarray(Image.open(out / f"page{p}.png").convert("RGBA")) for p in range(pages)]
        saved_m = [np.asarray(Image.open(out / f"page{p}_m.png").convert("RGBA")) for p in range(pages)]
        for i, f in enumerate(group):
            slot, alt, p, x, _y_bl, w, h, _, _, _, y_top = rows[i]
            if not (np.array_equal(saved_c[p][y_top:y_top + h, x:x + w], f["colour"])
                    and np.array_equal(saved_m[p][y_top:y_top + h, x:x + w], f["mask_out"])):
                raise SystemExit(f"round trip failed for {file_name}-{slot}{'x' if alt else ''}")
        rows.sort(key=lambda r: (r[0], r[1]))
        with open(out / "frames.tsv", "w", encoding="utf-8", newline="\n") as fh:
            fh.write("slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n")
            for slot, alt, p, x, y_bl, w, h, px, py, ppu, _ in rows:
                fh.write(f"{slot}\t{alt}\t{p}\t{x}\t{y_bl}\t{w}\t{h}\t{px:.9g}\t{py:.9g}\t{ppu:g}\n")
        origin = Counter(f["from"] for f in group)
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
            "teamColour": ("source mask red preserved" if args.preserve_team_colour and args.team_mask_strength == 1.0
                           else "source mask red attenuated" if args.preserve_team_colour
                           else "none (mask red zeroed)"),
            "teamMaskStrength": args.team_mask_strength if args.preserve_team_colour else 0.0,
            "teamMaskRedPixels": team_pixels,
            "spriteScale": args.sprite_scale,
            "source": ({"index": str(Path(args.index).resolve()), "indexSha256": sha256(args.index),
                        "atlasSha256": sha256(args.atlas), "maskSha256": sha256(args.mask)} if all(base) else None),
            "framesFrom": dict(sorted(origin.items())),
            "replacements": [dict(r, framesHere=origin.get(r["group"], 0)) for r in replacements],
            "roundTrip": "every crop read back identical",
        }
        (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
        retention = prune_backups(out, 'atlas', verified_success=True)
        print('## storage retention', json.dumps(retention))
        print(f"{args.unit}/{file_name}: {len(group)} frames on {pages} page(s) of width {args.page_size}, "
              f"heights {page_h}; from {dict(sorted(origin.items()))}; round trip OK"
              + (f"; earlier output moved to {earlier}" if earlier else ""))


if __name__ == "__main__":
    main()
