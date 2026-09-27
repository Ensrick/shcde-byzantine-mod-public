"""Pack a complete private Kenchoo Cataphract render without touching production art.

Run from the repository root after both Blender render processes have finished::

    pwsh -NoProfile -File art/cataphract/b3/build_kenchoo_atlas.ps1

The only published atlas is runtime/preview/out/cataphract_kenchoo/
identity_units/Cataphract/. Temporary finish and pack files stay under the
candidate root and are removed after a successful pack. An earlier candidate
atlas is moved to that root's pack_backups/; the production identity_units/
Cataphract atlas is never read or changed.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image


REPO = Path(__file__).resolve().parents[3]
CANDIDATE = REPO / "runtime" / "preview" / "out" / "cataphract_kenchoo"
RAW = CANDIDATE / "raw"
DESTINATION = CANDIDATE / "identity_units" / "Cataphract"
TOOLS = REPO / "runtime" / "preview" / "tools"
FINISH = REPO / "art" / "hoplite" / "sprites" / "finish_sprites.py"
sys.path.insert(0, str(TOOLS))
import unit_cataphract_kenchoo as unit  # noqa: E402
from unit_cataphract import frames as base_frames  # noqa: E402


COUNTS = {
    "walk_A": 256, "walk_B": 256,
    "gallop_A": 256, "gallop_B": 256,
    "idle_A": 96, "idle_B": 96,
    "celebrate_A": 96, "celebrate_B": 96,
    "melee_A": 144, "melee_B": 144,
    "deathA": 192, "deathB": 192,
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def within_candidate(path):
    """Reject links or path mistakes that could point at the production atlas."""
    resolved = path.resolve()
    require(resolved.is_relative_to(CANDIDATE.resolve()), f"path leaves candidate root: {path}")
    return resolved


def png(path, size):
    require(path.is_file() and path.stat().st_size > 0, f"missing frame: {path}")
    with Image.open(path) as image:
        require(image.size == size and image.mode == "RGBA", f"wrong PNG size/mode: {path}")
        image.verify()


def preflight():
    """Check every raw frame before alpha masks or temporary output are written."""
    require(CANDIDATE.resolve().is_relative_to((REPO / "runtime" / "preview" / "out").resolve()),
            "candidate output is outside preview/out")
    within_candidate(RAW)
    require(RAW.is_dir(), f"missing raw render: {RAW}")
    require(unit.UNIT == "CataphractKenchoo" and unit.FILE == "body_knight" and unit.MAX_SLOT == 1823,
            "candidate module no longer describes the Knight carrier")
    require(list(unit.BLOCKS) == list(COUNTS), "candidate block plan changed")
    actual_groups = {p.name for p in RAW.iterdir() if p.is_dir()}
    require(actual_groups == set(COUNTS),
            f"raw groups incomplete or unexpected: missing {sorted(set(COUNTS) - actual_groups)}, "
            f"extra {sorted(actual_groups - set(COUNTS))}")

    blend = unit.BLEND.resolve()
    module = Path(unit.__file__).resolve()
    require(blend.is_file() and module.is_file(), "candidate blend or module is missing")
    blend_sha, module_sha = digest(blend), digest(module)
    source_rel = blend.relative_to(REPO).as_posix()
    proof = REPO / "art" / "horse" / "candidates" / "kenchoo_composite" / "_work" / "kenchoo_cc0_geared_PROOF.blend"
    horse_loader = REPO / "art" / "cataphract" / "b3" / "cat_horse.py"
    calibration = REPO / "art" / "cataphract" / "b3" / "_work" / "kenchoo_ride_calibration.json"
    for input_path in (proof, horse_loader, calibration):
        require(input_path.is_file(), f"candidate input missing: {input_path}")
    require(json.loads(calibration.read_text(encoding="utf-8")).get("proof_sha256") == digest(proof),
            "Kenchoo calibration belongs to a different proof blend")

    fingerprint = camera = None
    all_slots = set()
    alpha_only = []
    first_frame_time = None
    for block, count in COUNTS.items():
        folder = within_candidate(RAW / block)
        manifest_path = folder / "frames.json"
        require(manifest_path.is_file(), f"{block}: render did not finalize frames.json")
        man = json.loads(manifest_path.read_text(encoding="utf-8"))
        require(man.get("schema") == "preview_unit_raw/1" and man.get("unit") == unit.UNIT
                and man.get("file") == unit.FILE and man.get("group") == block,
                f"{block}: raw manifest identity differs")
        require(man.get("render", {}).get("samples") == 64, f"{block}: expected final 64-sample render")
        require(man.get("fingerprint"), f"{block}: missing render fingerprint")
        if fingerprint is None:
            fingerprint, camera = man["fingerprint"], man["camera"]
        require(man["fingerprint"] == fingerprint and man["camera"] == camera,
                f"{block}: render settings or camera differ from other blocks")
        # The candidate wrapper's frames() enforces a Blender-session source
        # freeze. The carrier slot plan itself comes from the unchanged base.
        expected = list(base_frames(block))
        require(len(expected) == count and len(man.get("frames", [])) == count,
                f"{block}: expected {count} complete frames")
        mask_mode = man.get("team_colour", {}).get("mask")
        require(mask_mode in ("rendered", "none"), f"{block}: unknown team-mask mode {mask_mode}")
        if mask_mode == "none":
            alpha_only.append(block)
        expected_pngs = set()
        expected_shadows = set()
        for rec, (phase, facing, alt, slot) in zip(man["frames"], expected):
            key = f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}"
            slot_name = f"body_knight-{slot}{'x' if alt else ''}"
            require(rec.get("key") == key and rec.get("slot") == slot_name
                    and rec.get("phase") == phase and rec.get("facing") == facing
                    and rec.get("alt") == alt, f"{block}: partial or reordered frame {key}")
            require(slot_name not in all_slots, f"duplicate carrier slot: {slot_name}")
            all_slots.add(slot_name)
            source = rec.get("source", {})
            require(source.get("source") == source_rel and source.get("sha256") == blend_sha
                    and source.get("unit_module") == module.name
                    and source.get("unit_module_sha256") == module_sha,
                    f"{block}/{key}: stale blend or unit-module source SHA")
            require(rec.get("image") == key + ".png"
                    and rec.get("raw_mask") == key + "_raw_m.png"
                    and rec.get("shadow") == key + ".shadow.npz",
                    f"{block}/{key}: incomplete frame file names")
            beauty = folder / rec["image"]
            raw_mask = folder / rec["raw_mask"]
            shadow = folder / rec["shadow"]
            png(beauty, (384, 384))
            first_frame_time = min(first_frame_time, beauty.stat().st_mtime_ns) if first_frame_time else beauty.stat().st_mtime_ns
            if mask_mode == "rendered":
                png(raw_mask, (384, 384))
            require(shadow.is_file() and shadow.stat().st_size > 0, f"{block}/{key}: missing shadow")
            expected_pngs.add(beauty.name)
            expected_pngs.add(raw_mask.name)
            expected_shadows.add(shadow.name)
        actual_pngs = {p.name for p in folder.glob("*.png")}
        actual_shadows = {p.name for p in folder.glob("*.shadow.npz")}
        require(actual_pngs <= expected_pngs and (mask_mode == "none" or actual_pngs == expected_pngs),
                f"{block}: stale or missing raw PNG files")
        require(actual_shadows == expected_shadows, f"{block}: stale or missing raw shadow files")
        for gear in man.get("gear", []):
            path = REPO / gear["path"]
            require(path.is_file() and digest(path) == gear["sha256"],
                    f"{block}: prepared gear changed since render: {path}")
    require(len(all_slots) == 2080, "candidate carrier slots are incomplete")
    # The raw schema records the blend and unit-module hashes, but not every
    # imported art file. Their timestamps must predate the first beauty frame;
    # the candidate renderer also freezes their hashes while it renders.
    live_sources = set(unit.INPUTS) | {
        "runtime/preview/tools/unit_cataphract.py",
        "runtime/preview/tools/unit_cataphract_kenchoo.py",
        "art/cataphract/b3/cat_horse.py",
    }
    live_sources.discard("art/cataphract/b3/cat_common.py")  # loaded from the pinned git blob
    for relative in sorted(live_sources):
        path = REPO / relative
        require(path.is_file() and path.stat().st_mtime_ns <= first_frame_time,
                f"candidate source changed after rendering began: {relative}")
    require(calibration.stat().st_mtime_ns <= first_frame_time,
            "Kenchoo calibration changed after rendering began")
    print(f"Preflight: all 12 blocks and 2,080 source-matched 64-sample frames complete; "
          f"alpha-only groups: {alpha_only or 'none'}", flush=True)
    return alpha_only


def run(*args):
    print("+", " ".join(map(str, args)), flush=True)
    subprocess.run([str(a) for a in args], cwd=REPO, check=True)


def validate_pack(folder):
    atlas = folder / "body_knight"
    man = json.loads((atlas / "manifest.json").read_text(encoding="utf-8"))
    cover = json.loads((atlas / "coverage.json").read_text(encoding="utf-8"))
    require(man["unit"] == "Cataphract" and man["file"] == "body_knight"
            and man["frames"] == 2080 and man["normal"] == 1568 and man["alternate"] == 512,
            "packed Cataphract atlas has wrong identity or frame totals")
    require(man["teamMaskStrength"] == 0.76 and man["teamMaskRedPixels"] > 0,
            "packed Cataphract team mask is missing")
    require(cover["complete"] and not cover["partial"] and not cover["missing"]
            and cover["frames"] == 2080, "Knight carrier coverage is incomplete")
    require(digest(atlas / "frames.tsv").upper() == man["framesSha256"], "slot table hash differs")
    for page in man["pages"]:
        require(digest(atlas / page["name"]).upper() == page["sha256"]
                and digest(atlas / page["mask"]).upper() == page["maskSha256"],
                f"page or mask hash differs: {page['name']}")
    png(folder / "button.png", (96, 76))


def main():
    alpha_only = preflight()
    # The temp folder and its contents are strictly inside the candidate root.
    with tempfile.TemporaryDirectory(prefix="pack_stage_", dir=CANDIDATE) as scratch:
        stage = within_candidate(Path(scratch))
        frames = stage / "frames"
        atlas_root = stage / "identity_units"
        if alpha_only:
            run(sys.executable, "-B", TOOLS / "alpha_masks.py", "--raw", RAW, "--groups", *alpha_only)
        run(sys.executable, "-B", FINISH, "--raw", RAW, "--out", frames, "--groups", *COUNTS)
        for block in COUNTS:
            finish_man = json.loads((frames / block / "frames.json").read_text(encoding="utf-8"))
            clipping = json.loads((frames / block / "clipping.json").read_text(encoding="utf-8"))
            require(not clipping and len(finish_man["frames"]) == COUNTS[block],
                    f"{block}: finished frames are clipped or incomplete")
            require(all(f["raw_mask_alpha_max_diff"] == 0 and f["team_on_shadow_only"] == 0
                        for f in finish_man["frames"]), f"{block}: raw/final mask alpha mismatch")
        run(sys.executable, "-B", TOOLS / "build_preview_assets.py", "--unit", "Cataphract",
            "--replace", frames, "--max-slot", "1823", "--out", atlas_root,
            "--preserve-team-colour", "--team-mask-strength", "0.76")
        packed = atlas_root / "Cataphract"
        run(sys.executable, "-B", TOOLS / "identity_coverage.py", packed / "body_knight")
        run(sys.executable, "-B", TOOLS / "unit_cataphract.py", "buttons", atlas_root)
        validate_pack(packed)

        within_candidate(DESTINATION)
        DESTINATION.parent.mkdir(parents=True, exist_ok=True)
        backup = None
        if DESTINATION.exists():
            backups = within_candidate(CANDIDATE / "pack_backups")
            backups.mkdir(exist_ok=True)
            n = 1
            while (backups / f"Cataphract.bak.v{n}").exists():
                n += 1
            backup = backups / f"Cataphract.bak.v{n}"
            os.replace(DESTINATION, backup)
        try:
            os.replace(packed, DESTINATION)
        except BaseException:
            if backup is not None and not DESTINATION.exists():
                os.replace(backup, DESTINATION)
            raise
        print(f"Candidate atlas ready: {DESTINATION}", flush=True)
        if backup is not None:
            print(f"Earlier candidate saved: {backup}", flush=True)


if __name__ == "__main__":
    main()
