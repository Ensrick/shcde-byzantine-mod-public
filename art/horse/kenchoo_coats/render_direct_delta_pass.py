"""Render private Kenchoo coat deltas at 16 samples for exact Cataphract poses.

Each pose renders Bay, Black, IronGrey and Chestnut in one Blender process.
The later atlas composer adds each coat-minus-Bay difference to the matching
64-sample base beauty. This preserves the original rider, barding, team masks
and alpha while reproducing the native coat shader, including UV seams and
specular light. The private proof blend and production atlas are never saved.

Run death blocks in a separate Blender process from all other blocks, because
the Cataphract poser has state-specific setup. Run with Blender -t 1 and OS
BelowNormal priority while the base render is active.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "runtime/preview/tools"), str(REPO / "art/hoplite/sprites")]
from apply_coat import apply_coat, COATS  # noqa: E402
from render_uv_atlas_pass import raw_frames  # noqa: E402
import render_sprites as rs  # noqa: E402
import unit_cataphract_kenchoo as cat  # noqa: E402

DEFAULT_RAW = REPO / "runtime/preview/out/cataphract_kenchoo/raw"
DEFAULT_OUT = REPO / "runtime/preview/out/cataphract_kenchoo/coat_delta"
TEXTURES = HERE / "_work/textures"
PROOF = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
SAMPLES = 16


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", nargs="+", required=True, choices=cat.BLOCKS)
    ap.add_argument("--keys", nargs="*", help="one or more frame keys for a smoke pass")
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--resume", action="store_true")
    return ap.parse_args(argv)


def texture_fingerprint():
    path = TEXTURES / "manifest.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    if meta.get("schema") != "kenchoo_uv_coats/1" or meta.get("proofSha256") != sha(PROOF):
        raise RuntimeError("Kenchoo coat textures are stale for the proof blend")
    source = REPO / meta["sourceAlbedo"]
    if sha(source) != meta["sourceSha256"] or meta["coats"]["Bay"]["sha256"] != meta["sourceSha256"]:
        raise RuntimeError("Bay is not byte-identical to packed source albedo")
    for coat in COATS:
        item = meta["coats"][coat]
        if sha(TEXTURES / item["filename"]) != item["sha256"]:
            raise RuntimeError(f"Kenchoo {coat} albedo differs from manifest")
    return sha(path)


def frame_records(root, block, raw, provenance, keys):
    output = root / block
    output.mkdir(parents=True, exist_ok=True)
    marker = output / "source.json"
    source = dict(provenance, block=block, rawSha256=sha(raw), textureManifestSha256=texture_fingerprint())
    if marker.exists():
        prior = json.loads(marker.read_text(encoding="utf-8"))
        if prior != source:
            raise RuntimeError(f"{block}: existing coat pass came from different source or textures")
    else:
        marker.write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")
    return output, source


def main():
    args = parse()
    if any(b.startswith("death") for b in args.blocks) and any(not b.startswith("death") for b in args.blocks):
        raise SystemExit("Render deaths separately from movement/melee")
    raw_root, out_root = args.raw.resolve(), args.out.resolve()
    if not raw_root.is_relative_to(DEFAULT_RAW.parent) or not out_root.is_relative_to(DEFAULT_OUT.parent):
        raise SystemExit("Kenchoo direct coat pass is restricted to candidate-local output")
    texture_sha = texture_fingerprint()
    bpy.ops.wm.open_mainfile(filepath=str(cat.BLEND))
    cfg_path = REPO / "art/hoplite/sprites/sprite_config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    rs.setup_render(cfg, SAMPLES)
    rs.setup_lights(cfg, cfg["lighting"]["preset"])
    scene = bpy.context.scene
    scene.render.use_motion_blur = False
    scene.render.use_border = False
    scene.render.dither_intensity = 0.0
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    camera = rs.Camera(cfg)
    poser = cat.Posing()
    provenance = {
        "schema": "kenchoo_direct_coat_delta/1", "unit": cat.UNIT, "file": cat.FILE,
        "proofSha256": sha(PROOF), "blendSha256": sha(cat.BLEND),
        "unitModuleSha256": sha(cat.__file__), "spriteConfigSha256": sha(cfg_path),
        "rendererSha256": sha(__file__), "samples": SAMPLES, "camera": camera.info(),
        "textureManifestSha256": texture_sha,
    }
    requested = set(args.keys or [])
    for block in args.blocks:
        raw_path = raw_root / block / "frames.json"
        raw = raw_frames(raw_path, block)
        if raw["frames"][0]["source"]["sha256"] != provenance["blendSha256"] or \
                raw["frames"][0]["source"]["unit_module_sha256"] != provenance["unitModuleSha256"]:
            raise RuntimeError(f"{block}: raw beauty came from a different blend or poser")
        output, source = frame_records(out_root, block, raw_path, provenance, requested)
        records = []
        for phase, facing, alt, slot in cat.frames(block):
            key = f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}"
            if requested and key not in requested:
                continue
            names = {coat: f"{key}_{coat}.png" for coat in COATS}
            paths = {coat: output / names[coat] for coat in COATS}
            if not (args.resume and all(path.is_file() and path.stat().st_size > 100
                                        for path in paths.values())):
                poser.pose(block, phase, alt)
                poser.face(block, facing)
                bpy.context.view_layer.update()
                body = bpy.data.objects.get("Kenchoo_Body_CC0_Gaits_PROOF")
                if body is None or body.type != "MESH":
                    raise RuntimeError("Kenchoo body missing after candidate pose setup")
                for coat in COATS:
                    apply_coat(body, coat)
                    temporary = output / f"{key}_{coat}.part.png"
                    scene.render.filepath = str(temporary)
                    bpy.ops.render.render(write_still=True)
                    if not temporary.is_file() or temporary.stat().st_size < 100:
                        raise RuntimeError(f"Failed to render {key} {coat}")
                    os.replace(temporary, paths[coat])
            records.append({"key": key, "slot": slot, "alt": bool(alt),
                            "images": {coat: {"name": names[coat], "sha256": sha(paths[coat])}
                                       for coat in COATS}})
            print("KENCHOO_DIRECT_DELTA", block, len(records), key, flush=True)
        complete = not requested and len(records) == len(raw["frames"])
        (output / "coat_pass.json").write_text(json.dumps({
            **source, "complete": complete, "frames": records}, indent=2) + "\n", encoding="utf-8")
        poser.restore()
        print("KENCHOO_DIRECT_DELTA_BLOCK", block, len(records), "complete", complete, flush=True)


if __name__ == "__main__":
    main()
