"""Render visible Kenchoo UV coordinates for the private Cataphract candidate.

This is one emission pass over the exact candidate poses, camera and facings.
The red/green channels carry UV multiplied by visible horse coverage; blue is
that coverage. Other meshes render opaque black, so tack, barding and rider
occlude the horse. Output is float16 NPZ data in top-left image order. The
source blend, installed art and production Cataphract atlas are never edited.

Run movement/melee blocks separately from deaths, as unit_cataphract requires.
The matching raw beauty frames must be complete before this pass is run.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PREVIEW = REPO / "runtime/preview/tools"
SPRITES = REPO / "art/hoplite/sprites"
sys.path[:0] = [str(PREVIEW), str(SPRITES)]
import render_sprites as rs  # noqa: E402
import unit_cataphract_kenchoo as cat  # noqa: E402

BODY = "Kenchoo_Body_CC0_Gaits_PROOF"
PROOF = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
DEFAULT_RAW = REPO / "runtime/preview/out/cataphract_kenchoo/raw"
DEFAULT_OUT = REPO / "runtime/preview/out/cataphract_kenchoo/uv_pass"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", nargs="+", required=True, choices=cat.BLOCKS)
    ap.add_argument("--keys", nargs="*", help="one or more frame keys for a smoke pass")
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--samples", type=int, default=0, help="default: sprite_config.json's beauty sample count")
    ap.add_argument("--resume", action="store_true")
    return ap.parse_args(argv)


def emission(name, color=None, uv=False):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    if uv:
        tex = nodes.new("ShaderNodeTexCoord")
        add = nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        add.inputs[1].default_value = (0.0, 0.0, 1.0)
        material.node_tree.links.new(tex.outputs["UV"], add.inputs[0])
        material.node_tree.links.new(add.outputs["Vector"], emit.inputs["Color"])
    else:
        emit.inputs["Color"].default_value = (*color, 1.0)
    material.node_tree.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return material


class VisibleUv:
    def __init__(self):
        self.body_material = emission("Kenchoo_Atlas_UV_Data", uv=True)
        self.black = emission("Kenchoo_Atlas_UV_Occluder", (0.0, 0.0, 0.0))
        self.slots = []
        self.added = []

    def apply(self):
        body = bpy.data.objects.get(BODY)
        if body is None or body.type != "MESH" or body.data.uv_layers.active.name != "UVMap":
            raise RuntimeError("Expected the Kenchoo body and its original UVMap")
        for obj in bpy.data.objects:
            if obj.type != "MESH" or obj.hide_render:
                continue
            replacement = self.body_material if obj == body else self.black
            if not obj.material_slots:
                obj.data.materials.append(replacement)
                self.added.append(obj.data)
            else:
                for i, slot in enumerate(obj.material_slots):
                    self.slots.append((obj, i, slot.material))
                    slot.material = replacement
        bpy.context.view_layer.update()

    def restore(self):
        for obj, i, original in self.slots:
            if i < len(obj.material_slots):
                obj.material_slots[i].material = original
        for mesh in self.added:
            if mesh.materials and mesh.materials[-1] == self.black:
                mesh.materials.pop(index=len(mesh.materials) - 1)
        self.slots.clear()
        self.added.clear()


def render_array(width, height, temporary):
    # In background Blender 4.4, Render Result exposes zero Python pixels.
    # A short-lived float EXR provides the untransformed emission values.
    scene = bpy.context.scene
    settings = scene.render.image_settings
    old = (scene.render.filepath, settings.file_format, settings.color_mode, settings.color_depth)
    temporary = Path(temporary)
    temporary.parent.mkdir(parents=True, exist_ok=True)
    try:
        settings.file_format = "OPEN_EXR"
        settings.color_mode = "RGBA"
        settings.color_depth = "32"
        scene.render.filepath = str(temporary)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(temporary), check_existing=False)
        try:
            values = np.empty(width * height * 4, dtype=np.float32)
            image.pixels.foreach_get(values)
        finally:
            bpy.data.images.remove(image)
    finally:
        scene.render.filepath, settings.file_format, settings.color_mode, settings.color_depth = old
        temporary.unlink(missing_ok=True)
    # Blender's pixel buffer starts at the bottom; atlas pages and PNGs start at the top.
    rgba = values.reshape(height, width, 4)[::-1].copy()
    if not np.isfinite(rgba).all() or rgba[..., 2].min() < -0.001 or rgba[..., 2].max() > 1.01:
        raise RuntimeError("Invalid visible-UV render data")
    if np.count_nonzero(rgba[..., 2] > 0.1) < 50:
        raise RuntimeError("Kenchoo body has too little visible coverage")
    return rgba[..., :3].astype(np.float16)


def raw_frames(path, block):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("unit") != cat.UNIT or data.get("file") != cat.FILE or data.get("group") != block:
        raise RuntimeError(f"{path}: not the matching Kenchoo raw block")
    records = {r["key"]: r for r in data["frames"]}
    expected = {f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}": (slot, alt)
                for phase, facing, alt, slot in cat.frames(block)}
    if set(records) != set(expected):
        raise RuntimeError(f"{block}: raw beauty coverage differs from the candidate planner")
    for key, (slot, alt) in expected.items():
        record = records[key]
        if record["slot"] != f"{cat.FILE}-{slot}{'x' if alt else ''}" or not (path.parent / record["image"]).is_file():
            raise RuntimeError(f"{block}: missing or mismatched raw beauty frame {key}")
    return data


def main():
    args = parse()
    if args.samples < 0 or args.samples > 256:
        raise SystemExit("--samples must be 1..256, or 0 for the configured count")
    if any(b.startswith("death") for b in args.blocks) and any(not b.startswith("death") for b in args.blocks):
        raise SystemExit("render deaths in a separate Blender process from movement/melee")
    raw_root, out_root = args.raw.resolve(), args.out.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(cat.BLEND))
    cfg_path = SPRITES / "sprite_config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    samples = args.samples or cfg["render"]["samples"]
    rs.setup_render(cfg, samples)
    rs.setup_lights(cfg, cfg["lighting"]["preset"])
    scene = bpy.context.scene
    scene.render.use_motion_blur = False
    scene.render.use_border = False
    scene.render.dither_intensity = 0.0
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    camera = rs.Camera(cfg)
    pose = cat.Posing()
    override = VisibleUv()
    provenance = {"proofSha256": sha(PROOF), "blendSha256": sha(cat.BLEND),
                  "unitModuleSha256": sha(cat.__file__), "spriteConfigSha256": sha(cfg_path),
                  "passSha256": sha(__file__), "samples": samples}
    selected = set(args.keys or [])
    for block in args.blocks:
        raw_path = raw_root / block / "frames.json"
        raw = raw_frames(raw_path, block)
        if raw["frames"][0]["source"]["sha256"] != provenance["blendSha256"] or \
                raw["frames"][0]["source"]["unit_module_sha256"] != provenance["unitModuleSha256"]:
            raise RuntimeError(f"{block}: raw beauty came from different blend or unit module")
        output = out_root / block
        output.mkdir(parents=True, exist_ok=True)
        fingerprint = hashlib.sha256(json.dumps({**provenance, "rawSha256": sha(raw_path), "block": block},
                                                sort_keys=True).encode()).hexdigest()
        records = []
        for phase, facing, alt, slot in cat.frames(block):
            key = f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}"
            if selected and key not in selected:
                continue
            path = output / f"{key}.npz"
            if args.resume and path.is_file():
                with np.load(path) as previous:
                    if str(previous["fingerprint"]) == fingerprint and previous["uv"].shape == (
                            camera.H, camera.W, 3):
                        records.append({"key": key, "slot": slot, "alt": bool(alt), "image": path.name,
                                        "sha256": sha(path)})
                        continue
            pose.pose(block, phase, alt)
            pose.face(block, facing)
            bpy.context.view_layer.update()
            try:
                override.apply()
                uv = render_array(camera.W, camera.H, output / f"{key}.tmp.exr")
            finally:
                override.restore()
            temporary = path.with_suffix(".npz.tmp")
            with temporary.open("wb") as fh:
                np.savez_compressed(fh, uv=uv, fingerprint=fingerprint)
            os.replace(temporary, path)
            records.append({"key": key, "slot": slot, "alt": bool(alt), "image": path.name,
                            "sha256": sha(path)})
            print("KENCHOO_UV", block, len(records), key, flush=True)
        (output / "uv_pass.json").write_text(json.dumps({
            "schema": "kenchoo_visible_uv/1", "unit": cat.UNIT, "file": cat.FILE, "block": block,
            "camera": camera.info(), "rawSha256": sha(raw_path), "fingerprint": fingerprint,
            **provenance, "frames": records}, indent=2) + "\n", encoding="utf-8")
        pose.restore()
        print("KENCHOO_UV_BLOCK", block, len(records), flush=True)


if __name__ == "__main__":
    main()
