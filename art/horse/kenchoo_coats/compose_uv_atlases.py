"""Make four private Kenchoo coat atlases from one Cataphract beauty atlas.

The candidate's visible-UV pass tells which finished sprite pixels show the
Kenchoo body. At those pixels, sample the source and four generated UV albedos
and apply their linear-light ratio to the already rendered beauty. This keeps
the original lighting, pose, rider, barding and projected shadow. Alpha,
frames.tsv and team-mask page bytes are copied exactly from the base atlas.

The default atlas is the private Cataphract-labelled install rehearsal under
out/cataphract_kenchoo/identity_units. The production Cataphract atlas and game
install are never read as output targets.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CANDIDATE_ROOT = REPO / "runtime/preview/out/cataphract_kenchoo"
DEFAULT_BASE = CANDIDATE_ROOT / "identity_units/Cataphract/body_knight"
DEFAULT_RAW = REPO / "runtime/preview/out/cataphract_kenchoo/raw"
DEFAULT_UV = REPO / "runtime/preview/out/cataphract_kenchoo/uv_pass"
DEFAULT_TEXTURES = HERE / "_work/textures"
DEFAULT_OUT = DEFAULT_BASE.parent / "coats"
PROOF = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
COATS = ("Bay", "Black", "IronGrey", "Chestnut")
SLOT = re.compile(r"^body_knight-(\d+)(x?)$")
CANVAS = (384, 384)
PIVOT_TOP = (192, 240)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def parse():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE)
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--uv", type=Path, default=DEFAULT_UV)
    ap.add_argument("--textures", type=Path, default=DEFAULT_TEXTURES)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--sample-key", help="write four full-canvas predictions for one existing raw frame")
    ap.add_argument("--sample-out", type=Path, default=HERE / "_work/sample")
    return ap.parse_args()


def srgb_to_linear(values):
    values = np.asarray(values, dtype=np.float32)
    return np.where(values <= 0.04045, values / 12.92, ((values + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(values):
    values = np.clip(values, 0.0, 1.0)
    return np.where(values <= 0.0031308, values * 12.92, 1.055 * values ** (1.0 / 2.4) - 0.055)


def sample_texture(texture, u, v):
    """Bilinear, repeating UV sample, matching Blender's Image Texture default."""
    height, width = texture.shape[:2]
    x = u * width - 0.5
    y = (1.0 - v) * height - 0.5
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    fx = (x - x0)[..., None]
    fy = (y - y0)[..., None]
    a = texture[y0 % height, x0 % width]
    b = texture[y0 % height, (x0 + 1) % width]
    c = texture[(y0 + 1) % height, x0 % width]
    d = texture[(y0 + 1) % height, (x0 + 1) % width]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def recolor(beauty, visible_uv, original, variant):
    """Recolor only visible horse pixels and preserve every original alpha byte."""
    if beauty.shape[:2] != visible_uv.shape[:2] or beauty.shape[2] != 4 or visible_uv.shape[2] != 3:
        raise ValueError("Beauty/visible-UV crop shape differs")
    coverage = np.clip(visible_uv[..., 2].astype(np.float32), 0.0, 1.0)
    if coverage.max() <= 0:
        return beauty.copy()
    selected = coverage > 1.0 / 1024.0
    u = np.zeros_like(coverage)
    v = np.zeros_like(coverage)
    np.divide(visible_uv[..., 0], coverage, out=u, where=selected)
    np.divide(visible_uv[..., 1], coverage, out=v, where=selected)
    source_albedo = sample_texture(original, u, v)
    coat_albedo = sample_texture(variant, u, v)
    ratio = np.divide(coat_albedo, np.maximum(source_albedo, 1e-4))
    # Dark unchanged pixels such as nostrils and tack should not amplify noise.
    ratio = np.where(source_albedo < 1e-3, 1.0, np.clip(ratio, 0.05, 8.0))
    base_linear = srgb_to_linear(beauty[..., :3].astype(np.float32) / 255.0)
    change = np.clip(base_linear * ratio, 0.0, 1.0)
    mixed = base_linear * (1.0 - coverage[..., None]) + change * coverage[..., None]
    result = beauty.copy()
    result[..., :3] = np.rint(linear_to_srgb(mixed) * 255.0).astype(np.uint8)
    # No UV coverage means byte-identical non-horse pixels, including the shadow.
    result[~selected, :3] = beauty[~selected, :3]
    return result


def textures(root):
    manifest_path = root / "manifest.json"
    meta = json.loads(manifest_path.read_text(encoding="utf-8"))
    if meta.get("schema") != "kenchoo_uv_coats/1" or meta.get("proofSha256", "").upper() != sha(PROOF):
        raise RuntimeError("Kenchoo texture manifest is stale for the composite proof")
    source = REPO / meta["sourceAlbedo"]
    if sha(source) != meta["sourceSha256"].upper():
        raise RuntimeError("Kenchoo source albedo differs from the texture manifest")
    paths = {coat: root / meta["coats"][coat]["filename"] for coat in COATS}
    for coat, path in paths.items():
        if sha(path) != meta["coats"][coat]["sha256"].upper():
            raise RuntimeError(f"{coat} texture differs from the manifest")
    with Image.open(source) as image:
        original = srgb_to_linear(np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0)
    variants = {}
    for coat, path in paths.items():
        with Image.open(path) as image:
            variants[coat] = srgb_to_linear(np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0)
        if variants[coat].shape != original.shape:
            raise RuntimeError(f"{coat} texture size differs from source")
    return meta, original, variants


def slot_pair(name):
    match = SLOT.fullmatch(name)
    if not match:
        raise RuntimeError(f"Unexpected raw slot {name}")
    return int(match[1]), int(bool(match[2]))


def source_records(raw_root, uv_root, all_blocks):
    """Verify every raw/UV key and SHA before writing any atlas page."""
    found = {}
    for block in all_blocks:
        raw_path = raw_root / block / "frames.json"
        uv_path = uv_root / block / "uv_pass.json"
        raw = json.loads(raw_path.read_text(encoding="utf-8"))
        uv = json.loads(uv_path.read_text(encoding="utf-8"))
        if raw.get("unit") != "CataphractKenchoo" or raw.get("file") != "body_knight" or \
                raw.get("group") != block or uv.get("schema") != "kenchoo_visible_uv/1" or \
                uv.get("unit") != "CataphractKenchoo" or uv.get("block") != block or \
                uv.get("rawSha256", "").upper() != sha(raw_path) or \
                uv.get("proofSha256", "").upper() != sha(PROOF) or \
                uv.get("camera") != raw.get("camera"):
            raise RuntimeError(f"{block}: raw/UV pass provenance differs")
        raw_by_key = {r["key"]: r for r in raw["frames"]}
        uv_by_key = {r["key"]: r for r in uv["frames"]}
        if set(raw_by_key) != set(uv_by_key):
            raise RuntimeError(f"{block}: visible-UV pass is incomplete")
        for key, record in raw_by_key.items():
            pair = slot_pair(record["slot"])
            candidate = uv_by_key[key]
            path = uv_path.parent / candidate["image"]
            if pair in found or (candidate["slot"], int(candidate["alt"])) != pair or \
                    sha(path) != candidate["sha256"].upper():
                raise RuntimeError(f"{block}: UV frame differs from raw beauty: {key}")
            found[pair] = {"block": block, "key": key, "uv": path,
                           "beauty": raw_path.parent / record["image"]}
    return found


def crop_for_row(row):
    width, height = int(row["w"]), int(row["h"])
    left = round(PIVOT_TOP[0] - float(row["pivot_x"]) * width)
    bottom = round(PIVOT_TOP[1] + float(row["pivot_y"]) * height)
    top = bottom - height
    if left < 0 or top < 0 or left + width > CANVAS[0] or bottom > CANVAS[1]:
        raise RuntimeError(f"Invalid visible-UV crop for {row['slot']} alt {row['alt']}")
    return left, top, left + width, bottom


def read_uv(path):
    with np.load(path) as data:
        uv = data["uv"].astype(np.float32)
    if uv.shape != (CANVAS[1], CANVAS[0], 3) or not np.isfinite(uv).all():
        raise RuntimeError(f"Invalid visible-UV data {path}")
    return uv


def sample(args, original, variants):
    block, separator, _rest = args.sample_key.rpartition("_p")
    if not separator or not block:
        raise RuntimeError(f"Invalid frame key: {args.sample_key}")
    uv_path = args.uv / block / f"{args.sample_key}.npz"
    beauty_path = args.raw / block / f"{args.sample_key}.png"
    with Image.open(beauty_path) as image:
        beauty = np.asarray(image.convert("RGBA")).copy()
    uv = read_uv(uv_path)
    args.sample_out.mkdir(parents=True, exist_ok=True)
    for coat in COATS:
        result = beauty.copy() if coat == "Bay" else recolor(beauty, uv, original, variants[coat])
        target = args.sample_out / f"{args.sample_key}_{coat}.png"
        Image.fromarray(result, "RGBA").save(target)
        print("KENCHOO_COAT_SAMPLE", coat, target)


def check_candidate_coats(base, root, source):
    """Validate the exact Bay copy and three recolors before promoting staging."""
    report = {"unit": "Cataphract", "base": str(base.relative_to(REPO)), "coats": {}}
    source_hash = sha(base / "manifest.json")
    for coat in COATS:
        folder = root / coat / source["file"]
        meta = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if meta.get("unit") != source["unit"] or meta.get("file") != source["file"] or \
                meta.get("frames") != source["frames"] or meta.get("framesSha256") != source["framesSha256"] or \
                meta.get("horseCoat", {}).get("name") != coat or \
                meta["horseCoat"].get("sourceAtlasSha256") != source_hash or \
                len(meta["pages"]) != len(source["pages"]) or \
                (folder / "frames.tsv").read_bytes() != (base / "frames.tsv").read_bytes():
            raise RuntimeError(f"{coat}: coat manifest or slot table differs from base")
        changed = 0
        page_hashes = []
        for page, original_page in zip(meta["pages"], source["pages"]):
            if page["name"] != original_page["name"] or page["mask"] != original_page["mask"] or \
                    page["width"] != original_page["width"] or page["height"] != original_page["height"] or \
                    page["maskSha256"] != original_page["maskSha256"]:
                raise RuntimeError(f"{coat}: page geometry or team mask metadata differs")
            colour = folder / page["name"]
            mask = folder / page["mask"]
            if sha(colour) != page["sha256"] or sha(mask) != page["maskSha256"] or \
                    mask.read_bytes() != (base / page["mask"]).read_bytes():
                raise RuntimeError(f"{coat}: page hash or team mask bytes differ")
            with Image.open(colour) as new_image, Image.open(base / page["name"]) as old_image:
                new = np.asarray(new_image.convert("RGBA"))
                old = np.asarray(old_image.convert("RGBA"))
                if new.shape != old.shape or not np.array_equal(new[..., 3], old[..., 3]):
                    raise RuntimeError(f"{coat}: page alpha differs from base")
                changed += int(np.count_nonzero(np.any(new[..., :3] != old[..., :3], axis=2)))
            if coat == "Bay" and page["sha256"] != original_page["sha256"]:
                raise RuntimeError("Bay colour page must be a byte-identical base copy")
            page_hashes.append(page["sha256"])
        if (coat == "Bay" and changed != 0) or (coat != "Bay" and changed <= 10000):
            raise RuntimeError(f"{coat}: unexpected changed RGB pixel count {changed}")
        report["coats"][coat] = {"changedRgbPixels": changed, "pageSha256": page_hashes}
    if len({tuple(item["pageSha256"]) for item in report["coats"].values()}) != 4:
        raise RuntimeError("Four candidate coats do not have distinct colour pages")
    return report


def build(args, texture_meta, original, variants):
    base = args.base
    manifest_path = base / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("unit") != "Cataphract" or manifest.get("file") != "body_knight" or \
            manifest.get("frames") != 2080:
        raise RuntimeError("Expected a complete isolated CataphractKenchoo base atlas")
    if sha(base / "frames.tsv") != manifest["framesSha256"].upper():
        raise RuntimeError("Base frame table hash differs from its manifest")
    for page in manifest["pages"]:
        if sha(base / page["name"]) != page["sha256"].upper() or \
                sha(base / page["mask"]) != page["maskSha256"].upper():
            raise RuntimeError("Base page or team mask hash differs from its manifest")
    with (base / "frames.tsv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    if len(rows) != 2080:
        raise RuntimeError("Base frame table does not contain 2,080 frames")
    blocks = ("walk_A", "walk_B", "gallop_A", "gallop_B", "idle_A", "idle_B",
              "celebrate_A", "celebrate_B", "melee_A", "melee_B", "deathA", "deathB")
    records = source_records(args.raw, args.uv, blocks)
    pairs = {(int(row["slot"]), int(row["alt"])) for row in rows}
    if len(pairs) != 2080 or pairs != set(records):
        raise RuntimeError("Base atlas frame table and visible-UV frames differ")
    staging = args.out.with_name(f"{args.out.name}.building.{os.getpid()}.{int(time.time())}")
    staging.mkdir(parents=True, exist_ok=False)
    pages_by_coat = {coat: [] for coat in COATS}
    changed = {coat: 0 for coat in COATS}
    rows_by_page = {}
    for row in rows:
        rows_by_page.setdefault(int(row["page"]), []).append(row)
    for page_number, info in enumerate(manifest["pages"]):
        with Image.open(base / info["name"]) as image:
            source = image.convert("RGBA")
        outputs = {coat: source.copy() for coat in COATS}
        for row in rows_by_page[page_number]:
            pair = int(row["slot"]), int(row["alt"])
            frame = records[pair]
            left, top, right, bottom = crop_for_row(row)
            uv = read_uv(frame["uv"])[top:bottom, left:right]
            x = int(row["x"])
            y = source.height - int(row["y"]) - int(row["h"])
            rect = x, y, x + int(row["w"]), y + int(row["h"])
            beauty = np.asarray(source.crop(rect)).copy()
            for coat in COATS:
                result = beauty.copy() if coat == "Bay" else recolor(beauty, uv, original, variants[coat])
                if not np.array_equal(result[..., 3], beauty[..., 3]):
                    raise RuntimeError(f"{frame['key']}: {coat} changed alpha")
                changed[coat] += int(np.count_nonzero(np.any(result[..., :3] != beauty[..., :3], axis=2)))
                outputs[coat].paste(Image.fromarray(result, "RGBA"), (x, y))
        for coat in COATS:
            folder = staging / coat / "body_knight"
            folder.mkdir(parents=True, exist_ok=True)
            colour_path = folder / info["name"]
            if coat == "Bay":
                shutil.copy2(base / info["name"], colour_path)
            else:
                outputs[coat].save(colour_path, optimize=True)
            shutil.copy2(base / info["mask"], folder / info["mask"])
            pages_by_coat[coat].append(dict(info, sha256=sha(colour_path)))
            print("KENCHOO_COAT_PAGE", coat, page_number, flush=True)
    for coat in COATS:
        folder = staging / coat / "body_knight"
        shutil.copy2(base / "frames.tsv", folder / "frames.tsv")
        rebuilt = dict(manifest, pages=pages_by_coat[coat], horseCoat={
            "name": coat, "sourceAtlasSha256": sha(manifest_path),
            "sourceTextureSha256": texture_meta["sourceSha256"].upper(),
            "coatTextureSha256": texture_meta["coats"][coat]["sha256"].upper(),
            "visibleUvPass": "art/horse/kenchoo_coats/render_uv_atlas_pass.py",
            "compositor": "art/horse/kenchoo_coats/compose_uv_atlases.py",
            "recolouredChannelPixels": changed[coat]})
        (folder / "manifest.json").write_text(json.dumps(rebuilt, indent=1) + "\n", encoding="utf-8")
    report = check_candidate_coats(base, staging, manifest)
    if args.out.exists():
        number = 1
        while args.out.with_name(f"{args.out.name}.bak.v{number}").exists():
            number += 1
        args.out.rename(args.out.with_name(f"{args.out.name}.bak.v{number}"))
    staging.rename(args.out)
    print("KENCHOO_COATS_COMPLETE", args.out, json.dumps(report["coats"]))


def main():
    args = parse()
    for field in ("base", "raw", "uv", "textures", "out", "sample_out"):
        setattr(args, field, getattr(args, field).resolve())
    if not args.sample_key and (not args.base.is_relative_to(CANDIDATE_ROOT) or
                                not args.out.is_relative_to(CANDIDATE_ROOT)):
        raise SystemExit("The Kenchoo coat builder writes only beneath out/cataphract_kenchoo")
    texture_meta, original, variants = textures(args.textures)
    if args.sample_key:
        sample(args, original, variants)
    else:
        build(args, texture_meta, original, variants)


if __name__ == "__main__":
    main()
