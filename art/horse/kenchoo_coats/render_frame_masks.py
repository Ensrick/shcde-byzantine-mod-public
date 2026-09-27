"""Exact-camera Kenchoo body/leg IDs for Cataphract sprite recolouring.

Use the private `unit_cataphract_kenchoo` pose planner. Workbench renders the
whole scene: non-body objects are black occluders; the body is red and its four
lower legs green. This yields an occlusion-correct mask without four expensive
Cycles beauty renders. Death blocks require a separate Blender process, just
as the production Cataphract renderer does. The source .blend is not saved.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "runtime/preview/tools"),
                str(REPO / "art/hoplite/sprites")]
from export_uv import BODY, LOWER_GROUPS  # noqa: E402
import render_sprites as rs  # noqa: E402
import unit_cataphract_kenchoo as cat  # noqa: E402

DEFAULT_OUT = REPO / "runtime/preview/out/cataphract_kenchoo/coat_masks"


def prepare_body_mask():
    body = bpy.data.objects[BODY]
    if body.type != "MESH":
        raise RuntimeError("Kenchoo body mesh is missing")
    for material in bpy.data.materials:
        material.diffuse_color = (0.0, 0.0, 0.0, 1.0)
    id_materials = {}
    for name, rgba in (("Body", (1.0, 0.0, 0.0, 1.0)),
                       ("LowerLeg", (0.0, 1.0, 0.0, 1.0))):
        mat = bpy.data.materials.new("Kenchoo_Coat_ID_" + name)
        mat.diffuse_color = rgba
        id_materials[name] = len(body.data.materials)
        body.data.materials.append(mat)
    names = {g.index: g.name for g in body.vertex_groups}
    count = {"body": 0, "lower": 0}
    for poly in body.data.polygons:
        selected = 0
        for index in poly.vertices:
            groups = body.data.vertices[index].groups
            if groups:
                selected += names[max(groups, key=lambda item: item.weight).group] in LOWER_GROUPS
        lower = selected >= len(poly.vertices) / 2
        poly.material_index = id_materials["LowerLeg" if lower else "Body"]
        count["lower" if lower else "body"] += 1
    if count["lower"] < 2000 or count["body"] < 6000:
        raise RuntimeError(f"Kenchoo body-mask topology changed: {count}")
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "FLAT"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.display.shading.show_object_outline = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    return count


def blacken_late_materials():
    for material in bpy.data.materials:
        if not material.name.startswith("Kenchoo_Coat_ID_"):
            material.diffuse_color = (0.0, 0.0, 0.0, 1.0)


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--blocks", nargs="+", required=True, choices=cat.BLOCKS)
    parser.add_argument("--keys", nargs="*")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--smoke", type=int, default=0)
    return parser.parse_args(argv)


def main():
    opts = args()
    # Opening a .blend can change Blender's process working directory. Resolve
    # the caller's output path first so relative CLI paths stay in the repo.
    out_root = opts.out.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(cat.BLEND))
    cfg = json.loads((REPO / "art/hoplite/sprites/sprite_config.json").read_text(encoding="utf-8"))
    rs.setup_render(cfg, 1)
    camera = rs.Camera(cfg)
    pose = cat.Posing()
    made = False
    proof = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
    proof_hash = hashlib.sha256(proof.read_bytes()).hexdigest()
    for block in opts.blocks:
        output = out_root / block
        output.mkdir(parents=True, exist_ok=True)
        rendered = []
        for phase, facing, alt, slot in cat.frames(block):
            key = f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}"
            if opts.keys and key not in opts.keys:
                continue
            if opts.smoke and len(rendered) >= opts.smoke:
                break
            pose.pose(block, phase, alt)
            pose.face(block, facing)
            bpy.context.view_layer.update()
            if not made:
                print("## Kenchoo body mask polygons", prepare_body_mask(), flush=True)
                made = True
            blacken_late_materials()
            path = output / (key + "_coat_m.png")
            bpy.context.scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            rendered.append({"key": key, "slot": slot, "alternate": alt, "image": path.name})
        (output / "coat_masks.json").write_text(json.dumps({
            "schema": "kenchoo_coat_frames/1", "block": block, "unit": cat.UNIT,
            "camera": camera.info(), "proofSha256": proof_hash,
            "frames": rendered}, indent=2) + "\n", encoding="utf-8")
        print("## Kenchoo coat block", block, len(rendered), flush=True)
        pose.restore()


if __name__ == "__main__":
    main()
