"""Render an action's phases through the atlas path for an author-facing clip (ART_PROCESS.md section 3).

Exactly render_sprites.py's own set-up: its Cycles settings, sprite camera, the config's lights, team regions,
material overrides, shaft readability and mask pass, from the sprite config the installed art uses (the team-colour
candidate config with sleeves matching trousers by default), plus the unit's material flags (HOPLITE_HELMET=metal -> art/hoplite/gear/helmet_metal
apply_from_env). Per-phase props come from the action's meta as the renderer's extras do (the shield alone, as
render_hoplite_rest.py's ShieldExtras; or spear and shield, as render_sprites.PropExtras without the deaths'
arrow and blood), and the left hand's per-phase finger pose when the action carries one. Writes <out>/<key>.png,
<key>_raw_m.png and clip.json; atlas_gif.py tints and assembles them. The base file is opened, never saved.

  set HOPLITE_HELMET=metal
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python art/hoplite/review/tools/atlas_clip.py -- --out <dir> \
      --source b6_rest_relaxed/D3/rest.json --action Hoplite_B6_Rest_Relaxed_D3_Phases --facings 2 5 --samples 32
"""

import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
ACTIONS = REPO / "art" / "hoplite" / "actions"
SPRITES = REPO / "art" / "hoplite" / "sprites"
GEAR = REPO / "art" / "hoplite" / "gear"
sys.path[:0] = [str(ACTIONS), str(SPRITES), str(GEAR)]
sys.dont_write_bytecode = True

import bpy  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common  # noqa: F401,E402  (the renderer's own import order: B4 retains B3's power grip)
import helmet_metal  # noqa: E402
import sleeve_colour  # noqa: E402
import beard_variant  # noqa: E402
import render_sprites as rs  # noqa: E402

DEFAULT_CONFIG = SPRITES / "candidates" / "sleeve_match" / "sprite_config.candidate.json"
FINGERS_L = sorted(n for n in b1.FINGERS if n.endswith("_l"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    p.add_argument("--base", type=Path, default=b2.BASE, help="isolated appearance candidate, original base by default")
    p.add_argument("--source", required=True, help="action file relative to art/hoplite/actions")
    p.add_argument("--action", required=True)
    p.add_argument("--phases", nargs="*", type=int, default=None, help="default: every phase of the action")
    p.add_argument("--facings", nargs="*", type=int, default=[2])
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--zoom", type=int, default=1, help="render at this multiple of the sprite's resolution (the same view, finer pixels)")
    p.add_argument("--key-suffix", default="", help="appended to the phase in the frame keys (the walk's x alternates: 'x')")
    p.add_argument("--hide-shield", action="store_true", help="diagnostic view only; leave source equipment unchanged")
    p.add_argument("--head-close", action="store_true", help="orthographic face fitting view with atlas materials/lights")
    p.add_argument("--body-close", action="store_true", help="equipped full figure fitting view with atlas materials/lights")
    args = p.parse_args(argv)
    args.config = args.config.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    cfg["blocks"] = {"clip": {"source": args.source, "action": args.action}}
    if args.zoom != 1:
        cfg["px_per_m"] *= args.zoom
        cfg["canvas"] = dict(cfg["canvas"], width=cfg["canvas"]["width"] * args.zoom, height=cfg["canvas"]["height"] * args.zoom,
                             pivot_px=[v * args.zoom for v in cfg["canvas"]["pivot_px"]])

    assert abs(cfg["ground_z"] - b1.GROUND_Z) < 1e-12
    args.base = args.base.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(args.base))
    ctx = b1.Ctx()
    assert ctx.uniform, "the renderer expects the uniform-scale base"
    if beard_variant.OBJECT in bpy.data.objects:
        beard_override = json.loads((args.base.parent / 'manifest.json').read_text())
        assert beard_override['candidate_sha256'].upper() == sha(args.base)
        assert beard_override['object'] == beard_variant.OBJECT
    else:
        beard_override = beard_variant.apply_from_env()
    moved = b2.attach_spear_to_palm(ctx)
    if ctx.ground:
        ctx.ground.hide_render = True
    rs.setup_render(cfg, args.samples)
    cam = rs.Camera(cfg)
    sleeve_override = sleeve_colour.apply(cfg.get("sleeve_colour_candidate"))
    touched, regions = rs.mark_team_region(ctx, cfg["team_colour"])
    material_overrides = rs.remap_render_materials(cfg.get("render_material_overrides", []))
    helmet_override = rs.helmet_material_override(cfg["render"].get("helmet_material_candidate"))
    helmet_flag = helmet_metal.apply_from_env()          # HOPLITE_HELMET=metal: the brushed-steel helmet
    albedo_by_material = cfg["team_colour"].get("neutral_albedo_by_material", {})
    neutral = [rs.neutralize_team(bpy.data.materials[m], albedo_by_material.get(m, cfg["team_colour"]["neutral_albedo"]))
               for m in touched]
    for o in bpy.data.objects:
        if o.name in rs.SHIELD_PARTS:
            o["sprite_shield"] = 1.0
        if o.name == b2.SPEAR:
            o["sprite_spear"] = 1.0
    mask_mat = rs.mask_material()
    if args.hide_shield:
        for obj in bpy.data.objects:
            if obj.name in rs.SHIELD_PARTS or obj.name == b2.SHIELD:
                obj.hide_render = True
    shafts = rs.Shafts(cfg["px_per_m"])
    read = cfg.get("readability", {})
    shaft_scale = read.get("shaft_scale", 1.0)
    for spec in read.get("shafts", []):
        if spec["object"] in bpy.data.objects:
            shafts.apply(bpy.data.objects[spec["object"]], spec["material"], shaft_scale)
    preset = cfg["lighting"]["preset"]
    light_info = rs.setup_lights(cfg, preset)
    base_fingers = {n: ctx.finger_pose[n].copy() for n in FINGERS_L}

    poses, bmeta, meta = rs.load_block(cfg, "clip")
    b2.attach_spear_to_palm(ctx, bmeta["grip_height_m"])
    phases = args.phases or sorted(poses)
    objs = {"shield": ctx.props[b2.SHIELD], "spear": ctx.props[b2.SPEAR]}
    rows = meta.get("objects_armature_space_4x4_row_major") or {}
    props_rows = meta.get("props_armature_space_4x4_row_major") or {}
    mats = {}
    for name, obj in objs.items():
        seq = rows.get(obj.name) or props_rows.get(name)
        if seq:
            mats[obj] = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in seq]
            assert len(mats[obj]) == len(poses), (obj.name, len(mats[obj]), len(poses))
    hook = b2.PhaseObjects(ctx, mats) if mats else None
    digits = meta.get("left_digit_pose_wxyz_per_phase")
    order = sorted(poses)

    manifest = {"schema": "hoplite_atlas_clip/1", "config": args.config.relative_to(REPO).as_posix(), "config_sha256": sha(args.config),
                "base": str(args.base), "base_sha256": sha(args.base), "rig": ctx.rig.name, "blender": bpy.app.version_string,
                "render": dict(cfg["render"], samples=args.samples), "lighting": light_info, "camera": cam.info(),
                "team_colour": {"status": cfg["team_colour"]["status"], "regions": regions, "neutral": neutral},
                "render_material_overrides": material_overrides, "helmet_material_override": helmet_override,
                "sleeve_colour_override": sleeve_override,
                "beard_variant": beard_override,
                "helmet_flag": {"env": f"{helmet_metal.ENV_FLAG}={os.environ.get(helmet_metal.ENV_FLAG, '')}", "applied": helmet_flag},
                "readability": {"shaft_scale": shaft_scale, "shafts": json.loads(json.dumps(shafts.report))},
                "spear_moved_to_palm_mm": moved, "source": bmeta, "props_per_phase": [o.name for o in mats],
                "left_fingers": "keyed per phase" if digits else "the base's fist", "phases": phases, "facings": args.facings,
                "zoom": args.zoom, "key_suffix": args.key_suffix,
                "diagnostic_hidden_shield": args.hide_shield, "frames": []}
    manifest['head_close_camera'] = args.head_close
    manifest['body_close_camera'] = args.body_close
    vl = bpy.context.view_layer
    t_all = time.time()
    for facing in args.facings:
        for phase in phases:
            key = f"p{phase:02d}{args.key_suffix}_f{facing}"
            for n in FINGERS_L:
                ctx.finger_pose[n] = Quaternion(digits[n][order.index(phase)]) if digits else base_fingers[n].copy()
            ctx.turntable.rotation_euler.z = b1.facing_turn(facing)
            b1.apply_pose(ctx, poses[phase])
            if hook:
                hook(order.index(phase))
            if args.head_close:
                focus = ctx.rig.matrix_world @ ctx.rig.pose.bones['Head'].matrix @ Vector((0, .04, 0))
                cam.cam.location = focus + Vector((0, -3, 0))
                cam.cam.rotation_euler = Vector((0, 1, 0)).to_track_quat('-Z', 'Y').to_euler()
                cam.cam.data.ortho_scale = .50
                bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = 512
                bpy.context.view_layer.update()
            elif args.body_close:
                focus = ctx.rig.matrix_world @ Vector((0, 0, .86))
                cam.cam.location = focus + Vector((0, -3, .25))
                cam.cam.rotation_euler = (focus-cam.cam.location).to_track_quat('-Z', 'Y').to_euler()
                cam.cam.data.ortho_scale = 1.9
                bpy.context.scene.render.resolution_x = 640
                bpy.context.scene.render.resolution_y = 800
                bpy.context.view_layer.update()
            rec = {"key": key, "phase": phase, "facing": facing, "turntable_deg": round(math.degrees(b1.facing_turn(facing)), 3)}
            for pass_name in ("beauty", "mask"):
                scene = bpy.context.scene
                if pass_name == "beauty":
                    vl.material_override = None
                    rs.set_view(scene, cfg["render"]["view_transform"], cfg["render"]["look"])
                    path = out / f"{key}.png"
                else:
                    vl.material_override = mask_mat
                    rs.set_view(scene, cfg["render"]["mask_view_transform"])
                    path = out / f"{key}_raw_m.png"
                t0 = time.time()
                rs.render_to(path)
                rec[f"{pass_name}_seconds"] = round(time.time() - t0, 1)
            vl.material_override = None
            rs.set_view(bpy.context.scene, cfg["render"]["view_transform"], cfg["render"]["look"])
            manifest["frames"].append(rec)
            print(f"## {key} beauty {rec['beauty_seconds']}s mask {rec['mask_seconds']}s", flush=True)
    if hook:
        hook.restore()
    for n in FINGERS_L:
        ctx.finger_pose[n] = base_fingers[n].copy()
    ctx.turntable.rotation_euler.z = 0.0
    manifest["seconds"] = round(time.time() - t_all, 1)
    (out / "clip.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## done", out, manifest["seconds"], "s", flush=True)


if __name__ == "__main__":
    main()
