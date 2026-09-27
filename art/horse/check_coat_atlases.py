"""Offline acceptance check for the four exact horse-coat atlases.

Verifies source/variant manifests, all SHA-256s, identical slot tables, team
masks and alpha silhouettes. Requires visible RGB differences in every coat.
The source sprites and game are never modified.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from recolor_coat import COATS, REPO


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def check(unit, base, root):
    source = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    assert digest(base / "frames.tsv") == source["framesSha256"]
    assert source["unit"] == unit
    output = {"unit": unit, "base": str(base.relative_to(REPO)), "coats": {}}
    source_alpha = {}
    for coat in COATS:
        folder = root / coat / source["file"]
        meta = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        assert meta["unit"] == unit and meta["file"] == source["file"]
        assert meta["frames"] == source["frames"] and meta["horseCoat"]["name"] == coat
        assert meta["horseCoat"]["sourceAtlasSha256"] == digest(base / "manifest.json")
        assert (folder / "frames.tsv").read_bytes() == (base / "frames.tsv").read_bytes()
        assert len(meta["pages"]) == len(source["pages"])
        changed = 0
        page_hashes = []
        for n, (page, original) in enumerate(zip(meta["pages"], source["pages"])):
            assert page["name"] == original["name"] and page["mask"] == original["mask"]
            assert (page["width"], page["height"], page["maskSha256"]) == (
                original["width"], original["height"], original["maskSha256"])
            colour, team = folder / page["name"], folder / page["mask"]
            assert digest(colour) == page["sha256"] and digest(team) == original["maskSha256"]
            assert team.read_bytes() == (base / original["mask"]).read_bytes()
            with Image.open(colour) as image, Image.open(base / original["name"]) as old:
                assert image.size == old.size == (page["width"], page["height"])
                new_pixels = np.asarray(image.convert("RGBA"))
                old_pixels = np.asarray(old.convert("RGBA"))
                assert np.array_equal(new_pixels[..., 3], old_pixels[..., 3]), (unit, coat, n, "alpha")
                if n not in source_alpha:
                    source_alpha[n] = hashlib.sha256(old_pixels[..., 3].tobytes()).hexdigest()
                changed += int(np.count_nonzero(np.any(new_pixels[..., :3] != old_pixels[..., :3], axis=2)))
            page_hashes.append(page["sha256"])
        assert changed > 10000, (unit, coat, changed)
        output["coats"][coat] = {"changedRgbPixels": changed, "pageSha256": page_hashes}
    # The four pages must differ from one another, not merely carry different labels.
    assert len({tuple(v["pageSha256"]) for v in output["coats"].values()}) == 4
    return output


def main():
    border = check("BorderRider", REPO / "art/border_rider/_work/private_atlas_shadowed/horse",
                   REPO / "runtime/preview/out/units/BorderRider/coats")
    cat = check("Cataphract", REPO / "runtime/preview/out/identity_units/Cataphract/body_knight",
                REPO / "runtime/preview/out/identity_units/Cataphract/coats")
    report = {"schema": "byzantine_horse_coat_acceptance/1", "results": [border, cat]}
    path = REPO / "art/horse/review/coat_atlas_checks.json"
    path.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for unit in report["results"]:
        print(unit["unit"], ", ".join(f"{coat} {item['changedRgbPixels']:,} px"
                                       for coat, item in unit["coats"].items()))
    print("HORSE COAT ATLAS CHECKS PASSED", path)


if __name__ == "__main__":
    main()
