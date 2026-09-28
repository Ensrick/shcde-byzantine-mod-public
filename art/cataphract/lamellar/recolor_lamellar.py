"""Build gold lamellar Cataphract atlases from steel atlases and exact material IDs.

The ID pass isolates only the rider's lamellar plates, the horse barding
plates and, with HELMET_GOLD, the helmet's metal (its steel and its aventail).
Horse coat, shield, mail, leather, weapon, team-colour cloth (the helmet's
plume among it), ground shadow, sprite alpha, and team masks are copied
unchanged.
"""

import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
COATS = ("Bay", "Black", "IronGrey", "Chestnut")
# the helmet gilded with the lamellar (material_mask.HELMET_GOLD, which this must match)
HELMET_GOLD = True
IDS = ("Sol_Lamellar_Light", "Sol_Lamellar_Dark", "cat_barding_1") + (
    ("Cataphract_Helmet_Steel", "Cataphract_Helmet_Scales") if HELMET_GOLD else ())
GOLD = np.array((1.34, 1.06, 0.54), dtype=np.float32)
MATERIAL_ID_PASS = "art/cataphract/lamellar/material_mask.py"
MASK_RENDERER = "art/cataphract/lamellar/render_lamellar_masks.py"
COMPOSITOR = "art/cataphract/lamellar/recolor_lamellar.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def recipe_sha(path):
    """Hash script text as LF, independent of Git's Windows checkout endings."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest().upper()


def colourize(beauty: Image.Image, ids: Image.Image,
              team_mask: Image.Image | None = None) -> Image.Image:
    """Muted gold with original shading; team-colour pixels stay exact."""
    if beauty.size != ids.size:
        raise ValueError(f"beauty/mask size differs: {beauty.size} / {ids.size}")
    if team_mask is not None and beauty.size != team_mask.size:
        raise ValueError(f"beauty/team-mask size differs: {beauty.size} / {team_mask.size}")
    original = np.asarray(beauty.convert("RGBA"), dtype=np.uint8)
    mask = np.asarray(ids.convert("RGBA"), dtype=np.float32) / 255.0
    # Workbench writes nonzero RGB even for fully transparent background pixels.
    # Its alpha is the silhouette coverage; multiplication also handles edges.
    weights = mask[..., :3] * mask[..., 3, None]
    total = np.clip(weights.sum(axis=2, keepdims=True), 0.0, 1.0)
    rgb = original[..., :3].astype(np.float32)
    luminance = rgb @ np.array((0.2126, 0.7152, 0.0722), dtype=np.float32)
    gold = np.clip(luminance[..., None] * GOLD, 0, 245)
    output = original.copy()
    output[..., :3] = np.clip(np.rint(rgb * (1.0 - total) + gold * total), 0, 255).astype(np.uint8)
    if team_mask is not None:
        # Material-ID and team-mask antialiasing can overlap at plate/cloth
        # boundaries. Any team-tinted pixel must retain its exact steel RGB.
        protected = np.asarray(team_mask.getchannel("R")) > 0
        output[protected, :3] = original[protected, :3]
    return Image.fromarray(output, "RGBA")


def sample(args):
    with Image.open(args.beauty) as image, Image.open(args.mask) as ids:
        steel = image.convert("RGBA")
        gold = colourize(steel, ids)
    # A paired frame at exact game scale; border and labels sit outside it.
    bounds = steel.getchannel("A").getbbox()
    assert bounds is not None
    steel, gold = steel.crop(bounds), gold.crop(bounds)
    gap, margin, label = 24, 14, 20
    w, h = steel.size
    sheet = Image.new("RGB", (2 * w + gap + 2 * margin, h + label + 2 * margin), (38, 39, 42))
    draw = ImageDraw.Draw(sheet)
    for n, (title, sprite) in enumerate((("Steel", steel), ("Gold", gold))):
        x = margin + n * (w + gap)
        sheet.paste(sprite, (x, margin + label), sprite)
        draw.text((x + 2, margin + 2), title, fill="white")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"native 1:1 steel/gold review: {args.out} ({w}x{h} sprite)")


def read_rows(atlas):
    with (atlas / "frames.tsv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def check_live_source(raw, source_hashes):
    """Reject raw frames whose recorded pose inputs no longer match disk."""
    sources = {
        (frame["source"]["source"], frame["source"]["sha256"],
         frame["source"]["unit_module"], frame["source"]["unit_module_sha256"])
        for frame in raw["frames"]
    }
    assert len(sources) == 1, (raw["group"], "mixed raw pose sources")
    blend, blend_hash, module, module_hash = sources.pop()
    assert Path(module).name == module, module
    for path, expected in ((REPO / blend, blend_hash),
                           (REPO / "runtime/preview/tools" / module, module_hash)):
        if path not in source_hashes:
            source_hashes[path] = sha(path).lower()
        assert source_hashes[path] == expected.lower(), (raw["group"], path, "source hash")


def raw_keys(raw_root, mask_root, unit):
    keys = {}
    blocks = 0
    raw_unit = None
    source_hashes = {}
    for path in sorted(raw_root.glob("*/frames.json")):
        block = path.parent.name
        source = json.loads(path.read_text(encoding="utf-8"))
        if block not in {"walk_A", "walk_B", "gallop_A", "gallop_B", "idle_A", "idle_B",
                         "celebrate_A", "celebrate_B", "melee_A", "melee_B", "deathA", "deathB"}:
            continue
        check_live_source(source, source_hashes)
        if raw_unit is None:
            raw_unit = source["unit"]
        assert source["unit"] == raw_unit
        # A promoted Kenchoo atlas may carry the installed Cataphract name
        # while its raw render provenance still says CataphractKenchoo.
        assert source["unit"] == unit or (source["unit"], unit) == ("CataphractKenchoo", "Cataphract")
        proof_path = mask_root / block / "mask_manifest.json"
        proof = json.loads(proof_path.read_text(encoding="utf-8"))
        assert proof["schema"] == "cataphract_lamellar_masks/1"
        assert proof["unit"] == raw_unit and proof["block"] == block
        assert proof["sourceFramesSha256"] == sha(path), f"stale material IDs: {block}"
        assert proof["materialIdPassSha256"] == recipe_sha(REPO / MATERIAL_ID_PASS), f"stale ID recipe: {block}"
        assert proof["maskRendererSha256"] == recipe_sha(REPO / MASK_RENDERER), f"stale renderer: {block}"
        assert tuple(proof["ids"]) == IDS
        assert proof["frames"] == len(source["frames"])
        assert proof["size"] == [384, 384]
        for frame in source["frames"]:
            name = frame["slot"].removeprefix("body_knight-")
            alt = name.endswith("x")
            slot = int(name[:-1] if alt else name)
            pair = (slot, int(alt))
            assert pair not in keys, pair
            key = frame["key"]
            mask = mask_root / block / (key + "_lamellar_m.png")
            assert mask.is_file(), mask
            keys[pair] = mask
        blocks += 1
    assert blocks == 12 and len(keys) == 2080, (blocks, len(keys))
    return keys


def raw_crop(row):
    w, h = int(row["w"]), int(row["h"])
    left = round(192 - float(row["pivot_x"]) * w)
    bottom = round(240 + float(row["pivot_y"]) * h)
    top = bottom - h
    assert left >= 0 and top >= 0 and left + w <= 384 and bottom <= 384
    return left, top, left + w, bottom


def build(args):
    source_root = args.coats.resolve()
    output_root = args.out.resolve()
    assert output_root != source_root and source_root not in output_root.parents
    assert output_root not in source_root.parents
    for coat in COATS:
        assert (source_root / coat / "body_knight" / "manifest.json").is_file(), coat
    base = source_root.parent / "body_knight"
    base_manifest_path = base / "manifest.json"
    base_manifest = json.loads(base_manifest_path.read_text(encoding="utf-8"))
    base_hash = sha(base_manifest_path)
    assert base_manifest["file"] == "body_knight" and base_manifest["frames"] == 2080
    first = source_root / COATS[0] / "body_knight"
    unit = json.loads((first / "manifest.json").read_text(encoding="utf-8"))["unit"]
    assert unit in ("Cataphract", "CataphractKenchoo"), unit
    assert base_manifest["unit"] == unit
    keys = raw_keys(args.raw.resolve(), args.mask_root.resolve(), unit)
    print(f"validated {len(keys)} exact material IDs from {unit}", flush=True)
    results = {}
    for coat in COATS:
        base = source_root / coat / "body_knight"
        manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
        rows = read_rows(base)
        assert manifest["unit"] == unit and manifest["file"] == "body_knight"
        assert manifest["frames"] == len(rows) == 2080
        assert manifest["horseCoat"]["name"] == coat
        assert manifest["horseCoat"]["sourceAtlasSha256"] == base_hash, f"stale steel coat: {coat}"
        assert manifest["framesSha256"] == base_manifest["framesSha256"]
        assert set((int(r["slot"]), int(r["alt"])) for r in rows) == set(keys)
        destination = output_root / coat / "body_knight"
        destination.mkdir(parents=True, exist_ok=True)
        by_page = {}
        for row in rows:
            by_page.setdefault(int(row["page"]), []).append(row)
        changed = 0
        pages = []
        for page_num, info in enumerate(manifest["pages"]):
            with Image.open(base / info["name"]) as image:
                page = image.convert("RGBA")
            with Image.open(base / info["mask"]) as image:
                team_page = image.convert("RGBA")
            assert page.size == team_page.size
            for row in by_page[page_num]:
                pair = (int(row["slot"]), int(row["alt"]))
                with Image.open(keys[pair]) as image:
                    assert image.size == (384, 384)
                    ids = image.convert("RGBA").crop(raw_crop(row))
                x = int(row["x"])
                y = page.height - int(row["y"]) - int(row["h"])
                rect = (x, y, x + int(row["w"]), y + int(row["h"]))
                before = page.crop(rect)
                after = colourize(before, ids, team_page.crop(rect))
                page.paste(after, (x, y))
                changed += int(np.count_nonzero(np.any(np.asarray(before)[..., :3] !=
                                                        np.asarray(after)[..., :3], axis=2)))
            colour = destination / info["name"]
            page.save(colour, optimize=True)
            team = destination / info["mask"]
            if not team.exists() or sha(team) != info["maskSha256"]:
                shutil.copy2(base / info["mask"], team)
            pages.append(dict(info, sha256=sha(colour)))
            print(coat, "page", page_num, "done", flush=True)
        shutil.copy2(base / "frames.tsv", destination / "frames.tsv")
        updated = dict(manifest, pages=pages, lamellar={
            "finish": "gold", "sourceAtlasSha256": sha(base / "manifest.json"),
            "materialIdPass": MATERIAL_ID_PASS, "materialIdPassSha256": recipe_sha(REPO / MATERIAL_ID_PASS),
            "maskRenderer": MASK_RENDERER, "maskRendererSha256": recipe_sha(REPO / MASK_RENDERER),
            "compositor": COMPOSITOR, "compositorSha256": recipe_sha(REPO / COMPOSITOR),
            "changedRgbPixels": changed})
        (destination / "manifest.json").write_text(json.dumps(updated, indent=1) + "\n", encoding="utf-8")
        assert changed > 10000, (coat, changed)
        results[coat] = changed
        print(coat, "gold atlas complete", changed, "changed RGB pixels", flush=True)
    print("all four gold coats:", results)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("sample")
    p.add_argument("--beauty", type=Path, required=True)
    p.add_argument("--mask", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = commands.add_parser("build")
    p.add_argument("--coats", type=Path, required=True)
    p.add_argument("--raw", type=Path, required=True)
    p.add_argument("--mask-root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    (sample if args.command == "sample" else build)(args)


if __name__ == "__main__":
    main()
