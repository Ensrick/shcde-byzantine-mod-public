"""Prove B4 changes only the 24 intended phase-4 melee carrier slots."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from PIL import Image


def rows(folder):
    with (folder / "frames.tsv").open(newline="", encoding="utf-8") as fh:
        return {(int(r["slot"]), int(r["alt"])): r for r in csv.DictReader(fh, delimiter="\t")}


def pages(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    out = {}
    for i, page in enumerate(manifest["pages"]):
        for label, name, digest in (("colour", "name", "sha256"), ("mask", "mask", "maskSha256")):
            path = folder / page[name]
            assert hashlib.sha256(path.read_bytes()).hexdigest().upper() == page[digest]
            out[i, label] = Image.open(path).convert("RGBA")
    return manifest, out


def crop(row, page_images, label):
    image = page_images[int(row["page"]), label]
    x, y, w, h = (int(row[k]) for k in ("x", "y", "w", "h"))
    return image.crop((x, image.height - y - h, x + w, image.height - y)).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", type=Path, required=True)
    ap.add_argument("--candidate", type=Path, required=True)
    args = ap.parse_args()
    old, new = (p.resolve() / "units/Hoplite/body_pikeman" for p in (args.baseline, args.candidate))
    old_rows, new_rows = rows(old), rows(new)
    assert len(old_rows) == len(new_rows) == 1270 and set(old_rows) == set(new_rows)
    old_manifest, old_pages = pages(old)
    new_manifest, new_pages = pages(new)
    assert (old_manifest["teamMaskStrength"], old_manifest["spriteScale"]) == (1.0, 0.9)
    assert (new_manifest["teamMaskStrength"], new_manifest["spriteScale"]) == (1.0, 0.9)
    source = json.loads((args.candidate / "merge_manifest.json").read_text(encoding="utf-8"))
    assert source["baseline_manifest_sha256"] == hashlib.sha256((old / "manifest.json").read_bytes()).hexdigest().upper()
    changed = set()
    for group in ("melee_level", "melee_up", "melee_down"):
        doc = json.loads((args.candidate / "frames" / group / "frames.json").read_text(encoding="utf-8"))
        for rec in doc["frames"]:
            if rec["phase"] == 4:
                assert rec["source"]["source"].startswith("b4_melee/")
                changed.add((int(rec["slot"].split("-")[1]), 0))
    assert len(changed) == 24
    different = set()
    for key in old_rows:
        a, b = old_rows[key], new_rows[key]
        same_meta = all(a[field] == b[field] for field in ("w", "h", "pivot_x", "pivot_y", "ppu"))
        same_pixels = same_meta and all(crop(a, old_pages, label) == crop(b, new_pages, label)
                                       for label in ("colour", "mask"))
        if not same_pixels:
            different.add(key)
        if key not in changed and not same_pixels:
            raise SystemExit(f"unintended packed change at slot {key}")
    if different != changed:
        raise SystemExit(f"intended phase-4 sprites did not all change: {changed - different}")
    print("PASS: 24 revised melee sprites, 1,246 byte-identical packed crops; full mask and 0.90 scale")


if __name__ == "__main__":
    main()
