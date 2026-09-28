"""Read-only coherence audit of all four uninstalled helmet-steel atlases."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = ROOT / "runtime/preview/out/hoplite_steel42_full"
BASE = ROOT / "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"
EXPECTED = {
    "main": ("body_pikeman", 1270, 1177, 128),
    "alert": ("body_pikeman_alert", 240, 239, 0),
    "rest": ("body_pikeman_rest", 256, 255, 0),
    "dig": ("body_pikeman_dig", 120, 119, 0),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


parser = argparse.ArgumentParser()
parser.add_argument("--stage", choices=(*EXPECTED, "all"), default="all")
args = parser.parse_args()
base_sha = sha(BASE)
total = 0
chosen = EXPECTED if args.stage == "all" else {args.stage: EXPECTED[args.stage]}
for stage, (file_name, count, max_slot, alternates) in chosen.items():
    # B5 C relaxed motion remains a separate author-review candidate; the
    # older rest/ path contains the rejected B4 stance and must be preserved.
    root = OUT / ("rest_c" if stage == "rest" else stage)
    darker = OUT / ("rest_c_darker" if stage == "rest" else f"{stage}_darker")
    groups = list((root / "raw").glob("*/frames.json"))
    assert groups, f"{stage}: no raw groups"
    raw_count = 0
    for group in groups:
        info = read(group)
        raw_count += len(info["frames"])
        assert info["base_sha256"].upper() == base_sha, f"{stage}: different base model"
        assert info["render"]["samples"] == 64
        changes = info["render_material_overrides"]
        assert len(changes) == 2, (stage, group, changes)
        assert any(x.get("to_material") == "Byzantine_Brown_Padded_Linen" and x.get("faces") == 1577
                   for x in changes), f"{stage}: padded skirt override absent"
        finish = next((x for x in changes if x.get("kind") == "helmet_material_only"), None)
        assert finish is not None and finish["object"] == "Byzantine_Fitted_Helmet" and finish["slot"] == 0
        assert finish["source_material_unchanged"] == "helmet_iron"
        assert finish["after"] == {"metallic": 0.9, "roughness": 0.3, "albedo_gain": 4.2}
    assert raw_count == count, f"{stage}: {raw_count} != {count}"
    manifest = read(darker / "units/Hoplite" / file_name / "manifest.json")
    packed = darker / "units/Hoplite" / file_name
    assert (manifest["frames"], manifest["normal"], manifest["alternate"],
            manifest["teamMaskStrength"], manifest["spriteScale"]) == (
                count, count - alternates, alternates, 1.0, 0.9), stage
    assert manifest["framesSha256"] == sha(packed / "frames.tsv")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    assert len(rows) == count
    slots = {(int(row["slot"]), int(row["alt"])) for row in rows}
    if stage == "main":
        expected = {(i, 0) for i in (*range(254), *range(290, 1178))} | {(i, 1) for i in range(128)}
    else:
        expected = {(i, 0) for i in range(max_slot + 1)}
    assert slots == expected, f"{stage}: slot coverage differs"
    for page in manifest["pages"]:
        assert page["sha256"] == sha(packed / page["name"])
        assert page["maskSha256"] == sha(packed / page["mask"])
    if stage == "alert":
        # The measured eight-facing proof was independently rendered before
        # this long build with the same full-scene Cycles settings.
        sample = HERE / "out/steel_42/frames/alert_private"
        for facing in range(8):
            stem = f"alert_private_p01_f{facing}"
            for suffix in (".png", "_m.png"):
                assert sha(root / "frames/alert_private" / (stem + suffix)) == sha(sample / (stem + suffix)), (
                    "alert sample changed", stem, suffix)
    print("PASS", stage, count, "frames", len(manifest["pages"]), "page(s)")
    total += count
if args.stage == "all":
    assert total == 1886
    print("PASS all four coherent helmet-steel atlases: 1,886 frames, untouched approved model")
