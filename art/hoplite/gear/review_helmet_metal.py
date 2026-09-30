"""Material-only proof renders for the Hoplite helmet (headless Blender 4.4): the atlas path's scene.

Opens the base the atlas renderer opens (b2_common.BASE), poses idle phase 1 with the renderer's own code
(render_sprites.load_block, b1_common.apply_pose), uses its camera, canvas, lighting preset and render
settings (sprite_config.json: Cycles CPU, hoplite-b, 64 samples), and renders the same frames with three
helmet materials:
  current   the saved helmet_iron (metallic 0.70, roughness 0.48, iron_dark.png);
  sol_h07   Sol's polished-steel candidate (render_sprites.helmet_material_override: 0.90 / 0.30, colour x 4.2);
  metal     helmet_metal.json (the CC0 brushed-steel set, box mapped).
Plus any sweep variants named below. For each: native 384 px frames at 8 facings (the 1x / 4x proof), a
close ortho render of the helmet at facings 3 and 1 (2000 px/m, same lights), and once, a helmet-iron
mask (only the helmet rendered, its mail slot transparent). Nothing is saved into the base.

    blender --background -t 2 --factory-startup --python-exit-code 1 \
        --python art/hoplite/gear/review_helmet_metal.py -- [--out DIR] [--facings 0 1 ...] [--quick]
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
HOPLITE = HERE.parent
sys.path.insert(0, str(HOPLITE / "sprites"))
sys.path.insert(0, str(HOPLITE / "actions"))
sys.path.insert(0, str(HERE))
import render_sprites as rs  # noqa: E402  (the atlas renderer: camera, lights, settings, Sol's override)
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import helmet_metal  # noqa: E402

SOL_H07 = {"object": "Byzantine_Fitted_Helmet", "source_material": "helmet_iron", "slot": 0,
           "metallic": 0.90, "roughness": 0.30, "albedo_gain": 4.2}
CLOSE_PPM = 2000.0
CLOSE_SCALE_M = 0.40


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, default=HOPLITE / "sprites" / "sprite_config.json")
    p.add_argument("--out", type=Path, default=HERE / "_work" / "helmet_metal")
    p.add_argument("--block", default="idle")
    p.add_argument("--phase", type=int, default=1)
    p.add_argument("--facings", nargs="*", type=int, default=list(range(8)))
    p.add_argument("--close-facings", nargs="*", type=int, default=[3, 1])
    p.add_argument("--samples", type=int)
    p.add_argument("--variants", nargs="*", default=["current", "sol_h07", "metal", "metal_m10", "metal_r35", "metal_uv"])
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


VARIANTS = {
    "current": None,
    "sol_h07": ("sol", None),
    "metal": ("metal", {}),
    "metal_m10": ("metal", {"metallic": 1.0}),
    "metal_r35": ("metal", {"roughness": {"target_mean": 0.35}}),
    "metal_uv": ("metal", {"mapping": {"mode": "uv"}}),
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def helmet_world(helmet):
    co = np.array([list(helmet.matrix_world @ v.co) for v in helmet.data.vertices])
    return co


def close_camera(cfg, cam, helmet):
    """An orthographic camera with the sprite camera's direction, centred on the helmet, 2000 px/m."""
    scene = bpy.context.scene
    obj = bpy.data.objects.get("Review_Close_Camera")
    if obj is None:
        obj = bpy.data.objects.new("Review_Close_Camera", bpy.data.cameras.new("Review_Close_Camera"))
        scene.collection.objects.link(obj)
    co = helmet_world(helmet)
    centre = Vector(co.mean(axis=0))
    obj.data.type = "ORTHO"
    obj.data.ortho_scale = CLOSE_SCALE_M
    obj.data.clip_start, obj.data.clip_end = 0.1, 20.0
    obj.location = centre - cam.d * 5.0
    obj.rotation_euler = cam.cam.rotation_euler
    return obj, int(round(CLOSE_SCALE_M * CLOSE_PPM))


def set_material(variant, helmet):
    kind = VARIANTS[variant]
    if kind is None:
        return None
    if kind[0] == "sol":
        return rs.helmet_material_override(dict(SOL_H07))
    return helmet_metal.apply(overrides=kind[1])


def unset_material(variant, helmet, saved):
    kind = VARIANTS[variant]
    if kind is None:
        return
    if kind[0] == "sol":
        slot = helmet.material_slots[0]
        slot.material = saved
        slot.link = "DATA"
        cand = bpy.data.materials.get("Candidate_Hoplite_Helmet_Iron")
        if cand is not None:
            bpy.data.materials.remove(cand)
        return
    helmet_metal.restore()


def main():
    args = parse()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    samples = args.samples or cfg["render"]["samples"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(b2.BASE))
    ctx = b1.Ctx()
    assert ctx.uniform
    moved = b2.attach_spear_to_palm(ctx)
    if ctx.ground:
        ctx.ground.hide_render = True
    rs.setup_render(cfg, samples)
    cam = rs.Camera(cfg)
    touched, regions = rs.mark_team_region(ctx, cfg["team_colour"])
    overrides = rs.remap_render_materials(cfg.get("render_material_overrides", []))
    albedo_by = cfg["team_colour"].get("neutral_albedo_by_material", {})
    neutral = [rs.neutralize_team(bpy.data.materials[m], albedo_by.get(m, cfg["team_colour"]["neutral_albedo"]))
               for m in touched]
    preset = cfg["lighting"]["preset"]
    lights = rs.setup_lights(cfg, preset)
    poses, bmeta, _meta = rs.load_block(cfg, args.block)
    assert args.phase in poses, sorted(poses)
    pose = poses[args.phase]
    b2.attach_spear_to_palm(ctx, bmeta["grip_height_m"])
    helmet = bpy.data.objects[b1.HELMET]
    saved_iron = helmet.material_slots[0].material
    saved_mail = helmet.material_slots[1].material
    mail_before = {k: round(float(saved_mail.node_tree.nodes["Principled BSDF"].inputs[k].default_value), 4)
                   for k in ("Metallic", "Roughness")}
    geo_hash = hashlib.sha256(np.ascontiguousarray(np.array([list(v.co) for v in helmet.data.vertices])).tobytes()).hexdigest()

    scene = bpy.context.scene
    manifest = {"schema": "hoplite_helmet_metal_review/1", "base": str(b2.BASE), "base_sha256": sha256(b2.BASE),
                "config": str(args.config), "config_sha256": sha256(args.config), "block": args.block,
                "phase": args.phase, "block_source": bmeta, "camera": cam.info(), "lighting": lights,
                "render": dict(cfg["render"], samples=samples), "spear_moved_to_palm_mm": moved,
                "team_colour": {"regions": regions, "neutral": neutral}, "render_material_overrides": overrides,
                "helmet": {"object": helmet.name, "mesh": helmet.data.name, "vertices": len(helmet.data.vertices),
                           "polygons": len(helmet.data.polygons), "vertex_sha256": geo_hash,
                           "slots": [s.material.name for s in helmet.material_slots],
                           "mail_before": mail_before},
                "close": {"px_per_m": CLOSE_PPM, "scale_m": CLOSE_SCALE_M}, "variants": {},
                "blender": bpy.app.version_string, "written": time.strftime("%Y-%m-%d %H:%M:%S")}

    def pose_facing(facing):
        ctx.turntable.rotation_euler.z = b1.facing_turn(facing)
        b1.apply_pose(ctx, pose)

    def render(path, camera, size):
        scene.camera = camera
        scene.render.resolution_x, scene.render.resolution_y = size, size
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        assert path.is_file(), path

    # helmet-iron mask: only the helmet, its mail slot transparent (object link), Raw view, Standard back after
    clear = bpy.data.materials.get("Review_Transparent") or bpy.data.materials.new("Review_Transparent")
    clear.use_nodes = True
    nt = clear.node_tree
    nt.nodes.clear()
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tr.outputs[0], o.inputs["Surface"])
    hidden = {}
    for ob in ctx.meshes:
        hidden[ob.name] = ob.hide_render
        ob.hide_render = ob is not helmet
    mail_slot = helmet.material_slots[1]
    mail_slot.link = "OBJECT"
    mail_slot.material = clear
    mask_dir = out / "mask"
    mask_dir.mkdir(exist_ok=True)
    t0 = time.time()
    for f in args.facings:
        pose_facing(f)
        render(mask_dir / f"{args.block}_p{args.phase:02d}_f{f}_iron.png", cam.cam, cam.W)
    for f in args.close_facings:
        pose_facing(f)
        ccam, size = close_camera(cfg, cam, helmet)
        render(mask_dir / f"close_f{f}_iron.png", ccam, size)
    mail_slot.material = saved_mail
    mail_slot.link = "DATA"
    for ob in ctx.meshes:
        ob.hide_render = hidden[ob.name]
    assert helmet.material_slots[1].material is saved_mail and helmet.material_slots[1].link == "DATA"
    print(f"## mask {time.time() - t0:.1f}s", flush=True)

    for variant in args.variants:
        assert variant in VARIANTS, variant
        vdir = out / variant
        vdir.mkdir(exist_ok=True)
        report = set_material(variant, helmet)
        assert helmet.material_slots[1].material is saved_mail
        assert helmet.data.materials[0] is saved_iron
        rec = {"material": report, "frames": {}, "close": {}}
        t0 = time.time()
        for f in args.facings:
            pose_facing(f)
            path = vdir / f"{args.block}_p{args.phase:02d}_f{f}.png"
            render(path, cam.cam, cam.W)
            rec["frames"][str(f)] = path.name
        for f in args.close_facings:
            pose_facing(f)
            ccam, size = close_camera(cfg, cam, helmet)
            path = vdir / f"close_f{f}.png"
            render(path, ccam, size)
            rec["close"][str(f)] = {"file": path.name, "size": size}
        rec["seconds"] = round(time.time() - t0, 1)
        manifest["variants"][variant] = rec
        print(f"## {variant} {rec['seconds']}s {report and report.get('after')}", flush=True)
        unset_material(variant, helmet, saved_iron)
        assert helmet.material_slots[0].material is saved_iron and helmet.material_slots[0].link == "DATA"

    mail_after = {k: round(float(saved_mail.node_tree.nodes["Principled BSDF"].inputs[k].default_value), 4)
                  for k in ("Metallic", "Roughness")}
    manifest["helmet"]["mail_after"] = mail_after
    manifest["helmet"]["vertex_sha256_after"] = hashlib.sha256(
        np.ascontiguousarray(np.array([list(v.co) for v in helmet.data.vertices])).tobytes()).hexdigest()
    manifest["base_saved"] = False          # this script has no save call; the base's SHA-256 above is its proof
    path = out / "manifest.json"
    if path.is_file():                      # a later run adds its variants to the same manifest
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("base_sha256") == manifest["base_sha256"] and old.get("config_sha256") == manifest["config_sha256"]:
            manifest["variants"] = {**old.get("variants", {}), **manifest["variants"]}
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## manifest", out / "manifest.json")


if __name__ == "__main__":
    main()
