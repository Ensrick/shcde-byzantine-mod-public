"""Cycles proof through the atlas path for the round-4 Hoplite rest review.

Renders the held rest phase of candidate D2 (and of Sol's C, for the same view) exactly as the sprite renderer
would: render_sprites.py's own Cycles settings, sprite camera, lights, team-colour regions, render material
overrides, shaft readability and mask pass, from the sprite config the installed rest atlas was rendered with
(the team-colour candidate config, unless --config says otherwise). Beauty and raw-mask frames at the front
facing (3) and the right-front three-quarter facing (2); make_package.py tints them the game's way. The only
things this script adds to the renderer's path are the per-phase shield matrices (as render_hoplite_rest.py's
ShieldExtras does) and D2's per-phase left finger pose. The base file is opened, never saved.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python art/hoplite/review/rest_round4_2026-09-29/render_cycles_proof.py -- --out <dir>
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
ACTIONS = REPO / "art" / "hoplite" / "actions"
SPRITES = REPO / "art" / "hoplite" / "sprites"
sys.path[:0] = [str(ACTIONS), str(SPRITES)]
sys.dont_write_bytecode = True

import bpy  # noqa: E402
from mathutils import Matrix, Quaternion  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common  # noqa: F401,E402  (the renderer's own import order: B4 retains B3's power grip)
import render_sprites as rs  # noqa: E402

DEFAULT_CONFIG = SPRITES / "candidates" / "team_colour" / "sprite_config.candidate.json"
VERSIONS = {
    "C": ("b5_rest_planted/lateral/rest.json", "Hoplite_B5_Rest_Lateral_Phases"),
    "D2": ("b6_rest_relaxed/D2/rest.json", "Hoplite_B6_Rest_Relaxed_D2_Phases"),
}
FINGERS_L = sorted(n for n in b1.FINGERS if n.endswith("_l"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    p.add_argument("--versions", nargs="*", default=list(VERSIONS))
    p.add_argument("--phases", nargs="*", type=int, default=[22])
    p.add_argument("--facings", nargs="*", type=int, default=[3, 2])
    p.add_argument("--samples", type=int, help="override for smoke tests; recorded in the manifest")
    args = p.parse_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    cfg["blocks"] = {v: {"source": src, "action": act} for v, (src, act) in VERSIONS.items()}
    samples = args.samples or cfg["render"]["samples"]

    # the renderer's own set-up, step for step as render_sprites.main() does it
    assert abs(cfg["ground_z"] - b1.GROUND_Z) < 1e-12
    bpy.ops.wm.open_mainfile(filepath=str(b2.BASE))
    ctx = b1.Ctx()
    assert ctx.uniform, "the renderer expects the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    if ctx.ground:
        ctx.ground.hide_render = True
    rs.setup_render(cfg, samples)
    cam = rs.Camera(cfg)
    touched, regions = rs.mark_team_region(ctx, cfg["team_colour"])
    material_overrides = rs.remap_render_materials(cfg.get("render_material_overrides", []))
    helmet_override = rs.helmet_material_override(cfg["render"].get("helmet_material_candidate"))
    albedo_by_material = cfg["team_colour"].get("neutral_albedo_by_material", {})
    neutral = [rs.neutralize_team(bpy.data.materials[m], albedo_by_material.get(m, cfg["team_colour"]["neutral_albedo"]))
               for m in touched]
    for o in bpy.data.objects:
        if o.name in rs.SHIELD_PARTS:
            o["sprite_shield"] = 1.0
        if o.name == b2.SPEAR:
            o["sprite_spear"] = 1.0
    mask_mat = rs.mask_material()
    shafts = rs.Shafts(cfg["px_per_m"])
    read = cfg.get("readability", {})
    shaft_scale = read.get("shaft_scale", 1.0)
    for spec in read.get("shafts", []):
        if spec["object"] in bpy.data.objects:
            shafts.apply(bpy.data.objects[spec["object"]], spec["material"], shaft_scale)
    preset = cfg["lighting"]["preset"]
    light_info = rs.setup_lights(cfg, preset)
    base_fingers = {n: ctx.finger_pose[n].copy() for n in FINGERS_L}
    shield = ctx.props[b2.SHIELD]

    manifest = {"schema": "hoplite_rest_review_cycles_proof/1", "config": str(args.config.relative_to(REPO).as_posix()),
                "config_sha256": sha(args.config), "base": str(b2.BASE), "base_sha256": sha(b2.BASE), "rig": ctx.rig.name,
                "blender": bpy.app.version_string, "render": dict(cfg["render"], samples=samples), "lighting": light_info,
                "camera": cam.info(), "team_colour": {"status": cfg["team_colour"]["status"], "regions": regions, "neutral": neutral},
                "render_material_overrides": material_overrides, "helmet_material_override": helmet_override,
                "readability": {"shaft_scale": shaft_scale, "shafts": json.loads(json.dumps(shafts.report))},
                "spear_moved_to_palm_mm": moved, "frames": []}
    vl = bpy.context.view_layer
    for version in args.versions:
        poses, bmeta, meta = rs.load_block(cfg, version)
        rows = meta["objects_armature_space_4x4_row_major"]
        assert set(rows) == {b2.SHIELD}, sorted(rows)
        mats = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in rows[b2.SHIELD]]
        hook = b2.PhaseObjects(ctx, {shield: mats})
        digits = meta.get("left_digit_pose_wxyz_per_phase")
        b2.attach_spear_to_palm(ctx, bmeta["grip_height_m"])
        for phase in args.phases:
            for facing in args.facings:
                key = f"{version}_p{phase:02d}_f{facing}"
                for n in FINGERS_L:
                    ctx.finger_pose[n] = Quaternion(digits[n][phase - 1]) if digits else base_fingers[n].copy()
                ctx.turntable.rotation_euler.z = b1.facing_turn(facing)
                b1.apply_pose(ctx, poses[phase])
                hook(phase - 1)
                rec = {"key": key, "version": version, "phase": phase, "facing": facing, "source": bmeta,
                       "left_fingers": "keyed per phase" if digits else "the base's fist",
                       "turntable_deg": round(b1.facing_turn(facing) * 180.0 / 3.141592653589793, 3)}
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
                    print(f"## {pass_name} {key} {rec[f'{pass_name}_seconds']}s", flush=True)
                vl.material_override = None
                rs.set_view(bpy.context.scene, cfg["render"]["view_transform"], cfg["render"]["look"])
                manifest["frames"].append(rec)
        hook.restore()
        for n in FINGERS_L:
            ctx.finger_pose[n] = base_fingers[n].copy()
    ctx.turntable.rotation_euler.z = 0.0
    (out / "proof.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## done", out, flush=True)


if __name__ == "__main__":
    main()
