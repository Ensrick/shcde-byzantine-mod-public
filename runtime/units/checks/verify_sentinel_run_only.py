"""Read-only check: a Sentinel atlas changes only the 256 jog slots.

Usage: py -3.13 -B verify_sentinel_run_only.py <installed body_archer> <candidate body_archer>
The candidate must keep every other frame's crop, mask, pivot, and PPU intact.
"""
import csv
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops


def rows(folder):
    with (folder / "frames.tsv").open(newline="", encoding="utf-8") as stream:
        return {(int(r["slot"]), int(r["alt"])): r for r in csv.DictReader(stream, delimiter="\t")}


def crop(pages, row):
    page = pages[int(row["page"])]
    x, y, w, h = (int(row[k]) for k in ("x", "y", "w", "h"))
    return page.crop((x, page.height - y - h, x + w, page.height - y))


def main(base, candidate):
    old, new = rows(base), rows(candidate)
    if old.keys() != new.keys() or len(old) != 1879:
        raise SystemExit("Sentinel carrier slot coverage differs from the installed atlas")
    run = {(s, a) for s, a in old if 128 <= s <= 255}
    if len(run) != 256 or any((s, a) not in old for s in range(128, 256) for a in (0, 1)):
        raise SystemExit("Sentinel jog must own exactly 256 normal/alternate slots")
    old_manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    new_manifest = json.loads((candidate / "manifest.json").read_text(encoding="utf-8"))
    if (old_manifest["normal"], old_manifest["alternate"]) != (1623, 256) or (
        new_manifest["normal"], new_manifest["alternate"]
    ) != (1623, 256):
        raise SystemExit("Sentinel atlas frame counts differ from the installed carrier")
    if new_manifest.get("framesFrom") != {"atlas": 1623, "run": 256}:
        raise SystemExit("Candidate is not a surgical Sentinel jog repack")
    if len(new_manifest.get("replacements", [])) != 1 or new_manifest["replacements"][0].get("group") != "run":
        raise SystemExit("Candidate replacements include an action other than the jog")
    old_pages = [Image.open(base / p["name"]).convert("RGBA") for p in old_manifest["pages"]]
    old_masks = [Image.open(base / p["mask"]).convert("RGBA") for p in old_manifest["pages"]]
    new_pages = [Image.open(candidate / p["name"]).convert("RGBA") for p in new_manifest["pages"]]
    new_masks = [Image.open(candidate / p["mask"]).convert("RGBA") for p in new_manifest["pages"]]
    changed = []
    for key, before in old.items():
        after = new[key]
        if key not in run and any(before[field] != after[field] for field in ("w", "h", "pivot_x", "pivot_y", "ppu")):
            raise SystemExit(f"Non-jog geometry changed: {key}")
        same_color = ImageChops.difference(crop(old_pages, before), crop(new_pages, after)).getbbox() is None
        same_mask = ImageChops.difference(crop(old_masks, before), crop(new_masks, after)).getbbox() is None
        if key not in run and (not same_color or not same_mask):
            raise SystemExit(f"Non-jog pixels changed: {key}")
        if key in run and not (same_color and same_mask):
            changed.append(key)
    if len(changed) < 200:
        raise SystemExit(f"Only {len(changed)} of 256 jog slots changed")
    print(json.dumps({"slots": len(old), "run_slots": len(run), "run_changed": len(changed),
                      "non_run_identical": len(old) - len(run)}, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: verify_sentinel_run_only.py <installed atlas> <candidate atlas>")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
