"""Offline acceptance for gold × four horse coats, with both weapon families."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from recolor_lamellar import (COATS, COMPOSITOR, MASK_RENDERER, MATERIAL_ID_PASS, REPO,
                              read_rows, recipe_sha, sha)


def check(source_root, gold_root):
    base = source_root.parent / "body_knight"
    base_manifest_path = base / "manifest.json"
    base_manifest = json.loads(base_manifest_path.read_text(encoding="utf-8"))
    base_hash = sha(base_manifest_path)
    all_hashes = []
    reports = {}
    for coat in COATS:
        source = source_root / coat / "body_knight"
        target = gold_root / coat / "body_knight"
        old = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
        new = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
        assert old["unit"] == new["unit"] and old["file"] == new["file"] == "body_knight"
        assert old["unit"] == base_manifest["unit"]
        assert old["frames"] == new["frames"] == 2080
        assert old["horseCoat"] == new["horseCoat"]
        assert old["horseCoat"]["sourceAtlasSha256"] == base_hash
        assert old["framesSha256"] == base_manifest["framesSha256"]
        assert new["lamellar"]["finish"] == "gold"
        assert new["lamellar"]["sourceAtlasSha256"] == sha(source / "manifest.json")
        for name, path in (("materialIdPass", MATERIAL_ID_PASS), ("maskRenderer", MASK_RENDERER),
                           ("compositor", COMPOSITOR)):
            assert new["lamellar"][name] == path
            assert new["lamellar"][name + "Sha256"] == recipe_sha(REPO / path)
        assert new["framesFrom"] == old["framesFrom"]
        assert new["framesFrom"]["walk_A"] == new["framesFrom"]["walk_B"] == 256
        assert new["framesFrom"]["melee_A"] == new["framesFrom"]["melee_B"] == 144
        assert new["framesFrom"]["deathA"] == new["framesFrom"]["deathB"] == 192
        assert (source / "frames.tsv").read_bytes() == (target / "frames.tsv").read_bytes()
        assert len(read_rows(target)) == 2080
        assert len(old["pages"]) == len(new["pages"])
        changed = 0
        page_hashes = []
        for old_page, new_page in zip(old["pages"], new["pages"]):
            assert old_page["name"] == new_page["name"]
            assert old_page["mask"] == new_page["mask"]
            assert old_page["width"] == new_page["width"]
            assert old_page["height"] == new_page["height"]
            assert old_page["maskSha256"] == new_page["maskSha256"]
            before, after = source / old_page["name"], target / new_page["name"]
            assert sha(before) == old_page["sha256"]
            assert sha(after) == new_page["sha256"]
            assert (source / old_page["mask"]).read_bytes() == (target / new_page["mask"]).read_bytes()
            with Image.open(before) as a, Image.open(after) as b:
                a = np.asarray(a.convert("RGBA"))
                b = np.asarray(b.convert("RGBA"))
                assert a.shape == b.shape
                assert np.array_equal(a[..., 3], b[..., 3]), (coat, old_page["name"], "alpha")
                with Image.open(source / old_page["mask"]) as team_image:
                    protected = np.asarray(team_image.getchannel("R")) > 0
                assert np.array_equal(a[protected, :3], b[protected, :3]), (
                    coat, old_page["name"], "team-colour RGB")
                changed += int(np.count_nonzero(np.any(a[..., :3] != b[..., :3], axis=2)))
            page_hashes.append(new_page["sha256"])
        assert changed == new["lamellar"]["changedRgbPixels"] and changed > 10000
        all_hashes.append(tuple(page_hashes))
        reports[coat] = changed
        print(coat, changed, "changed RGB pixels", flush=True)
    assert len(set(all_hashes)) == len(COATS), "gold atlases collapsed distinct horse coats"
    print("GOLD CATAPHRACT ATLAS CHECKS PASSED", reports)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--coats", type=Path, required=True)
    parser.add_argument("--gold", type=Path, required=True)
    args = parser.parse_args()
    check(args.coats, args.gold)


if __name__ == "__main__":
    main()
