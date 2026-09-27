"""Build private Kenchoo coat atlases from native 16-sample colour deltas.

The matching Bay/variant low-sample pair isolates the actual material change
from lighting and rider detail. Add that delta to the 64-sample private base
atlas per exact frame slot, weighting antialiased edges by the raw body alpha's
share of the finished (body plus projected shadow) alpha. The Bay page,
team-mask pages and frames.tsv are byte-identical copies of the base atlas;
every alpha byte is also preserved.
"""

import argparse
import csv
import json
import os
import shutil
import time
from pathlib import Path

import numpy as np
from PIL import Image

from compose_uv_atlases import (  # candidate-only shared geometry/validator
    CANDIDATE_ROOT, DEFAULT_BASE, DEFAULT_RAW, HERE, PROOF, REPO,
    COATS, CANVAS, check_candidate_coats, crop_for_row, sha, slot_pair,
)

DEFAULT_PASS = CANDIDATE_ROOT / "coat_delta"
DEFAULT_OUT = DEFAULT_BASE.parent / "coats"
TEXTURES = HERE / "_work/textures"
BLOCKS = ("walk_A", "walk_B", "gallop_A", "gallop_B", "idle_A", "idle_B",
          "celebrate_A", "celebrate_B", "melee_A", "melee_B", "deathA", "deathB")
RENDERER = HERE / "render_direct_delta_pass.py"
SPRITE_CONFIG = REPO / "art/hoplite/sprites/sprite_config.json"


def parse():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE)
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--pass-root", type=Path, default=DEFAULT_PASS)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--sample-key", help="compose one raw frame before atlases are ready")
    ap.add_argument("--sample-out", type=Path, default=HERE / "_work/direct_delta_sample")
    return ap.parse_args()


def texture_manifest():
    path = TEXTURES / "manifest.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    if meta.get("schema") != "kenchoo_uv_coats/1" or meta.get("proofSha256", "").upper() != sha(PROOF):
        raise RuntimeError("Kenchoo texture manifest differs from the proof")
    if sha(REPO / meta["sourceAlbedo"]) != meta["sourceSha256"].upper() or \
            meta["coats"]["Bay"]["sha256"] != meta["sourceSha256"]:
        raise RuntimeError("Bay must match the packed source albedo")
    for coat in COATS:
        info = meta["coats"][coat]
        if sha(TEXTURES / info["filename"]) != info["sha256"].upper():
            raise RuntimeError(f"{coat} albedo differs from texture manifest")
    return meta, sha(path)


def read_rgba(path):
    with Image.open(path) as image:
        value = np.asarray(image.convert("RGBA"))
    if value.shape != (CANVAS[1], CANVAS[0], 4):
        raise RuntimeError(f"Unexpected full-canvas coat frame {path}")
    return value


def recolor(beauty, bay, variant, body_alpha=None):
    """Apply the native coat delta to the body share of each finished pixel."""
    if beauty.shape != bay.shape or beauty.shape != variant.shape or beauty.shape[2] != 4:
        raise RuntimeError("Base and direct coat frame crops differ")
    if not np.array_equal(bay[..., 3], variant[..., 3]):
        raise RuntimeError("Direct Bay/variant render alpha differs")
    if body_alpha is None:
        body_alpha = beauty[..., 3]
    if body_alpha.shape != beauty.shape[:2] or np.any(body_alpha > beauty[..., 3]):
        raise RuntimeError("Raw body alpha differs from finished alpha")
    result = beauty.copy()
    difference = variant[..., :3].astype(np.float32) - bay[..., :3].astype(np.float32)
    body_share = np.divide(body_alpha.astype(np.float32),
                           np.maximum(beauty[..., 3].astype(np.float32), 1.0),
                           out=np.zeros(beauty.shape[:2], dtype=np.float32),
                           where=beauty[..., 3] > 0)
    new_rgb = np.rint(np.clip(beauty[..., :3].astype(np.float32) +
                               difference * body_share[..., None], 0, 255)).astype(np.uint8)
    result[..., :3] = np.where(body_alpha[..., None] > 0, new_rgb, beauty[..., :3])
    return result


def validated_records(raw_root, pass_root, texture_sha):
    found = {}
    for block in BLOCKS:
        raw_path = raw_root / block / "frames.json"
        pass_path = pass_root / block / "coat_pass.json"
        raw = json.loads(raw_path.read_text(encoding="utf-8"))
        delta = json.loads(pass_path.read_text(encoding="utf-8"))
        if raw.get("unit") != "CataphractKenchoo" or raw.get("file") != "body_knight" or \
                raw.get("group") != block or delta.get("schema") != "kenchoo_direct_coat_delta/1" or \
                not delta.get("complete") or delta.get("unit") != raw["unit"] or \
                delta.get("file") != raw["file"] or delta.get("block") != block or \
                delta.get("camera") != raw.get("camera") or delta.get("samples") != 16 or \
                delta.get("rawSha256", "").upper() != sha(raw_path) or \
                delta.get("textureManifestSha256", "").upper() != texture_sha or \
                delta.get("proofSha256", "").upper() != sha(PROOF) or \
                delta.get("rendererSha256", "").upper() != sha(RENDERER) or \
                delta.get("spriteConfigSha256", "").upper() != sha(SPRITE_CONFIG):
            raise RuntimeError(f"{block}: coat pass provenance is stale or incomplete")
        if delta.get("blendSha256", "").upper() != raw["frames"][0]["source"]["sha256"].upper() or \
                delta.get("unitModuleSha256", "").upper() != raw["frames"][0]["source"]["unit_module_sha256"].upper():
            raise RuntimeError(f"{block}: coat pass rendered a different blend or poser")
        raw_by_key = {item["key"]: item for item in raw["frames"]}
        pass_by_key = {item["key"]: item for item in delta["frames"]}
        if set(raw_by_key) != set(pass_by_key):
            raise RuntimeError(f"{block}: incomplete direct coat frame coverage")
        for key, original in raw_by_key.items():
            pair = slot_pair(original["slot"])
            item = pass_by_key[key]
            if pair in found or (item["slot"], int(item["alt"])) != pair or \
                    set(item["images"]) != set(COATS):
                raise RuntimeError(f"{block}: direct coat key/slot mismatch at {key}")
            paths = {}
            for coat in COATS:
                image = item["images"][coat]
                path = pass_path.parent / image["name"]
                if not path.is_file() or sha(path) != image["sha256"].upper():
                    raise RuntimeError(f"{block}: direct {coat} frame SHA mismatch at {key}")
                paths[coat] = path
            raw_beauty = raw_path.parent / original["image"]
            if not raw_beauty.is_file():
                raise RuntimeError(f"{block}: missing source raw beauty at {key}")
            found[pair] = {"key": key, "images": paths, "raw": raw_beauty}
    return found


def sample(args):
    block, separator, _tail = args.sample_key.rpartition("_p")
    if not separator or not block:
        raise RuntimeError("--sample-key must be an exact candidate frame key")
    base = read_rgba(args.raw / block / f"{args.sample_key}.png")
    bay = read_rgba(args.pass_root / block / f"{args.sample_key}_Bay.png")
    args.sample_out.mkdir(parents=True, exist_ok=True)
    for coat in COATS:
        result = base.copy() if coat == "Bay" else recolor(
            base, bay, read_rgba(args.pass_root / block / f"{args.sample_key}_{coat}.png"))
        target = args.sample_out / f"{args.sample_key}_{coat}.png"
        Image.fromarray(result, "RGBA").save(target)
        print("KENCHOO_DIRECT_DELTA_SAMPLE", coat, target)


def build(args, texture_meta, texture_sha):
    base = args.base
    manifest_path = base / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("unit") != "Cataphract" or manifest.get("file") != "body_knight" or \
            manifest.get("frames") != 2080 or sha(base / "frames.tsv") != manifest["framesSha256"].upper():
        raise RuntimeError("Expected a complete isolated CataphractKenchoo base atlas")
    for page in manifest["pages"]:
        if sha(base / page["name"]) != page["sha256"].upper() or \
                sha(base / page["mask"]) != page["maskSha256"].upper():
            raise RuntimeError("Base atlas page or team mask hash differs")
    with (base / "frames.tsv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    if len(rows) != 2080:
        raise RuntimeError("Base atlas frame table does not have 2,080 slots")
    records = validated_records(args.raw, args.pass_root, texture_sha)
    pairs = {(int(row["slot"]), int(row["alt"])) for row in rows}
    if len(pairs) != 2080 or pairs != set(records):
        raise RuntimeError("Base atlas slots and direct coat frames differ")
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
        outputs = {coat: source.copy() for coat in COATS if coat != "Bay"}
        for row in rows_by_page[page_number]:
            frame = records[int(row["slot"]), int(row["alt"])]
            left, top, right, bottom = crop_for_row(row)
            x = int(row["x"])
            y = source.height - int(row["y"]) - int(row["h"])
            rect = x, y, x + int(row["w"]), y + int(row["h"])
            beauty = np.asarray(source.crop(rect)).copy()
            body_alpha = read_rgba(frame["raw"])[top:bottom, left:right, 3]
            bay = read_rgba(frame["images"]["Bay"])[top:bottom, left:right]
            for coat in COATS[1:]:
                variant = read_rgba(frame["images"][coat])[top:bottom, left:right]
                result = recolor(beauty, bay, variant, body_alpha)
                if not np.array_equal(result[..., 3], beauty[..., 3]):
                    raise RuntimeError(f"{frame['key']}: {coat} changed alpha")
                changed[coat] += int(np.count_nonzero(np.any(result[..., :3] != beauty[..., :3], axis=2)))
                outputs[coat].paste(Image.fromarray(result, "RGBA"), (x, y))
        for coat in COATS:
            folder = staging / coat / "body_knight"
            folder.mkdir(parents=True, exist_ok=True)
            colour = folder / info["name"]
            if coat == "Bay":
                shutil.copy2(base / info["name"], colour)
            else:
                outputs[coat].save(colour, optimize=True)
            shutil.copy2(base / info["mask"], folder / info["mask"])
            pages_by_coat[coat].append(dict(info, sha256=sha(colour)))
            print("KENCHOO_DIRECT_DELTA_PAGE", coat, page_number, flush=True)
    for coat in COATS:
        folder = staging / coat / "body_knight"
        shutil.copy2(base / "frames.tsv", folder / "frames.tsv")
        rebuilt = dict(manifest, pages=pages_by_coat[coat], horseCoat={
            "name": coat, "sourceAtlasSha256": sha(manifest_path),
            "sourceTextureSha256": texture_meta["sourceSha256"].upper(),
            "coatTextureSha256": texture_meta["coats"][coat]["sha256"].upper(),
            "renderPass": "art/horse/kenchoo_coats/render_direct_delta_pass.py",
            "compositor": "art/horse/kenchoo_coats/compose_direct_delta_atlases.py",
            "samples": 16, "recolouredChannelPixels": changed[coat]})
        (folder / "manifest.json").write_text(json.dumps(rebuilt, indent=1) + "\n", encoding="utf-8")
    report = check_candidate_coats(base, staging, manifest)
    if args.out.exists():
        number = 1
        while args.out.with_name(f"{args.out.name}.bak.v{number}").exists():
            number += 1
        args.out.rename(args.out.with_name(f"{args.out.name}.bak.v{number}"))
    staging.rename(args.out)
    print("KENCHOO_DIRECT_DELTA_COMPLETE", args.out, json.dumps(report["coats"]))


def main():
    args = parse()
    for field in ("base", "raw", "pass_root", "out", "sample_out"):
        setattr(args, field, getattr(args, field).resolve())
    if not args.raw.is_relative_to(CANDIDATE_ROOT) or \
            not args.pass_root.is_relative_to(CANDIDATE_ROOT) or \
            not args.out.is_relative_to(CANDIDATE_ROOT):
        raise SystemExit("Kenchoo direct delta composer is candidate-local only")
    texture_meta, texture_sha = texture_manifest()
    if args.sample_key:
        sample(args)
    else:
        if not args.base.is_relative_to(CANDIDATE_ROOT):
            raise SystemExit("Base atlas must be the isolated Kenchoo candidate")
        build(args, texture_meta, texture_sha)


if __name__ == "__main__":
    main()
