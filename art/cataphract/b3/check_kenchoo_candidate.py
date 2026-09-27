"""Read-only acceptance of the complete private Kenchoo Cataphract art set.

Checks the isolated base atlas, all four steel coats, all four gold coats,
their 2,080 raw frame sources, and the exact provenance chain. Does not
promote art or touch the installed game.
"""

import copy
import json
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[3]
ROOT = REPO / "runtime" / "preview" / "out" / "cataphract_kenchoo"
UNIT = ROOT / "identity_units" / "Cataphract"
BASE = UNIT / "body_knight"
STEEL = UNIT / "coats"
GOLD = UNIT / "gold" / "coats"
RAW = ROOT / "raw"
MASKS = ROOT / "lamellar_masks"
COATS = ("Bay", "Black", "IronGrey", "Chestnut")

sys.path.insert(0, str(REPO / "art" / "horse" / "kenchoo_coats"))
sys.path.insert(0, str(REPO / "art" / "cataphract" / "lamellar"))
import check_gold_atlases as gold_check  # noqa: E402
import check_lamellar_masks as mask_check  # noqa: E402
import compose_direct_delta_atlases as coat_build  # noqa: E402
from compose_uv_atlases import check_candidate_coats, sha  # noqa: E402
import pack_kenchoo_identity as base_build  # noqa: E402


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def manifest(path):
    return json.loads((path / "manifest.json").read_text(encoding="utf-8"))


def directory_names(path):
    require(path.is_dir(), f"missing candidate directory: {path}")
    return {item.name for item in path.iterdir() if item.is_dir()}


def check_chain(coat, base_meta, steel_meta, gold_meta, base_sha, steel_sha):
    require(steel_meta["unit"] == gold_meta["unit"] == base_meta["unit"] == "Cataphract",
            f"{coat}: unit identity differs")
    require(steel_meta["file"] == gold_meta["file"] == base_meta["file"] == "body_knight",
            f"{coat}: atlas file identity differs")
    require(steel_meta["frames"] == gold_meta["frames"] == base_meta["frames"] == 2080,
            f"{coat}: slot count differs")
    require(steel_meta["framesSha256"] == gold_meta["framesSha256"] == base_meta["framesSha256"],
            f"{coat}: frame table differs")
    require(steel_meta["horseCoat"]["name"] == gold_meta["horseCoat"]["name"] == coat,
            f"{coat}: coat identity differs")
    require(steel_meta["horseCoat"]["sourceAtlasSha256"] == base_sha,
            f"{coat}: steel coat belongs to a stale base atlas")
    require(gold_meta["horseCoat"] == steel_meta["horseCoat"] and
            gold_meta["lamellar"]["sourceAtlasSha256"] == steel_sha,
            f"{coat}: gold coat belongs to a stale steel atlas")


def reject_stale_mix(base_meta, steel, gold, base_sha, steel_shas):
    """Prove the chain check rejects stale steel and cross-coat gold metadata."""
    bad_steel = copy.deepcopy(steel["Bay"])
    bad_steel["horseCoat"]["sourceAtlasSha256"] = "0" * 64
    bad_gold = copy.deepcopy(gold["Black"])
    for label, coat, steel_meta, gold_meta in (
        ("stale steel", "Bay", bad_steel, gold["Bay"]),
        ("cross-coat gold", "Bay", steel["Bay"], bad_gold),
    ):
        try:
            check_chain(coat, base_meta, steel_meta, gold_meta, base_sha, steel_shas[coat])
        except RuntimeError:
            continue
        raise RuntimeError(f"negative provenance test accepted {label}")


def main():
    require(directory_names(STEEL) == set(COATS), "steel coat directories are incomplete or mixed")
    require(directory_names(GOLD) == set(COATS), "gold coat directories are incomplete or mixed")

    base_build.preflight()
    base_build.validate_pack(UNIT)
    base_meta = manifest(BASE)
    require(base_meta["teamMaskStrength"] == 0.76 and base_meta["teamMaskRedPixels"] > 0,
            "base team mask is missing")
    base_sha = sha(BASE / "manifest.json")

    _, texture_sha = coat_build.texture_manifest()
    records = coat_build.validated_records(RAW, ROOT / "coat_delta", texture_sha)
    require(len(records) == 2080, "direct coat passes do not cover the carrier")
    steel_report = check_candidate_coats(BASE, STEEL, base_meta)

    mask_count = 0
    for block in base_build.COUNTS:
        count, _ = mask_check.check(RAW, MASKS, block)
        mask_count += count
    require(mask_count == 2080, "gold material IDs do not cover the carrier")
    gold_check.check(STEEL, GOLD)

    steel_meta = {coat: manifest(STEEL / coat / "body_knight") for coat in COATS}
    gold_meta = {coat: manifest(GOLD / coat / "body_knight") for coat in COATS}
    steel_shas = {coat: sha(STEEL / coat / "body_knight" / "manifest.json") for coat in COATS}
    for coat in COATS:
        check_chain(coat, base_meta, steel_meta[coat], gold_meta[coat], base_sha, steel_shas[coat])
    reject_stale_mix(base_meta, steel_meta, gold_meta, base_sha, steel_shas)
    print("KENCHOO CANDIDATE ACCEPTED: base + 4 steel + 4 gold, 2,080 slots; "
          "source/alpha/team-mask/provenance checks passed; stale mixes rejected")
    print("CANDIDATE ROOT", UNIT)
    print("BASE MANIFEST SHA256", base_sha)
    print("STEEL CHANGED RGB", {coat: steel_report["coats"][coat]["changedRgbPixels"]
                                for coat in COATS})


if __name__ == "__main__":
    main()
