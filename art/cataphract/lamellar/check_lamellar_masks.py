"""Validate sealed Cataphract gold material-ID masks before composing atlases."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from recolor_lamellar import (IDS, MATERIAL_ID_PASS, MASK_RENDERER, REPO,
                              check_live_source, recipe_sha, sha)


_source_hashes = {}


def check(raw_root, mask_root, block):
    source = raw_root / block / "frames.json"
    raw = json.loads(source.read_text(encoding="utf-8"))
    check_live_source(raw, _source_hashes)
    proof = json.loads((mask_root / block / "mask_manifest.json").read_text(encoding="utf-8"))
    assert raw["group"] == proof["block"] == block
    assert raw["unit"] == proof["unit"]
    assert proof["schema"] == "cataphract_lamellar_masks/1"
    assert tuple(proof["ids"]) == IDS and proof["size"] == [384, 384]
    assert proof["frames"] == len(raw["frames"])
    assert proof["sourceFramesSha256"] == sha(source)
    assert proof["materialIdPassSha256"] == recipe_sha(REPO / MATERIAL_ID_PASS)
    assert proof["maskRendererSha256"] == recipe_sha(REPO / MASK_RENDERER)
    totals = np.zeros(3, dtype=np.int64)
    expected = set()
    for frame in raw["frames"]:
        path = mask_root / block / (frame["key"] + "_lamellar_m.png")
        expected.add(path.name)
        with Image.open(path) as image:
            assert image.size == (384, 384), path
            pixels = np.asarray(image.convert("RGBA"))
        coverage = (pixels[..., :3] > 128) & (pixels[..., 3, None] > 128)
        totals += coverage.sum(axis=(0, 1))
        assert np.any(coverage), path
    actual = {p.name for p in (mask_root / block).glob("*_lamellar_m.png")}
    assert actual == expected, (block, len(actual), len(expected))
    assert np.all(totals > 0), (block, totals)
    return len(expected), totals.tolist()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--masks", type=Path, required=True)
    parser.add_argument("--blocks", nargs="*")
    args = parser.parse_args()
    blocks = args.blocks or sorted(p.name for p in args.masks.iterdir() if (p / "mask_manifest.json").is_file())
    assert blocks, "no sealed lamellar mask blocks"
    total = 0
    for block in blocks:
        frames, ids = check(args.raw, args.masks, block)
        total += frames
        print(f"{block}: {frames} masks, visible light/dark/barding pixels {ids}")
    print(f"LAMELLAR MATERIAL IDS PASSED: {total} masks across {len(blocks)} blocks")


if __name__ == "__main__":
    main()
