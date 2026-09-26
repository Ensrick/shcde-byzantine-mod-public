"""Offline Hoplite ladder-climb review from the existing shared 12-pose body motion.

Run with the Hoplite outfit, never the approved base blend as an output::

    blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/outfits/outfit_hoplite.blend --python art/hoplite/actions/b4_ladder_climb.py

Pass ``-- quick`` to validate without rendering. This script does not save a .blend, edit B3,
write a runtime atlas, or touch the installed game.
"""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(ART / "shared_motions"))
import sm_common as sm  # noqa: E402

from sm_common import b1, b2, vc, uvec  # noqa: E402

STAGE = HERE / "b4_ladder_climb"
WORK = STAGE / "_work"
MOTION = ART / "shared_motions" / "data" / "ladder.json"
OUTFIT = ART / "outfits" / "outfit_hoplite.blend"
PHASES = 12
FACINGS = tuple(f"g{i}" for i in range(8))
SOURCE_ACTION = "Shared_Ladder_Climb"
SHIELD_NAME = b2.SHIELD
SPEAR_NAME = b2.SPEAR
SHIELD_BACK_FWD = -0.33   # metres in the Hoplite's unit-local frame (negative = behind)
SHIELD_CENTRE_Z = 1.52
MAX_UPRIGHT_DEG = 18.0

# Keep every output in this isolated candidate directory, not shared_motions or B3.
b1.DATA = b2.DATA = vc.DATA = STAGE
b1.WORK = b2.WORK = vc.WORK = WORK
b1.REVIEW = vc.REVIEW = STAGE / "review"


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--quick", action="store_true", help="geometry validation only")
    p.add_argument("--back-fwd", type=float, default=SHIELD_BACK_FWD,
                   help="shield socket forward position in metres; negative is behind the climber")
    p.add_argument("--centre-z", type=float, default=SHIELD_CENTRE_Z)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shield_on_spine(ctx, back_fwd, centre_z):
    """Change only the in-memory shield parent. Its straps/rivets stay children of the board."""
    shield = ctx.props[SHIELD_NAME]
    spear = ctx.props[SPEAR_NAME]
    # A bare-handed ladder climb keeps the long spear out of every frame.
    spear.hide_render = True
    centre = uvec(fwd=back_fwd, up=centre_z)
    # The authored shield strap socket's +Y is its painted front, +Z its oval's long axis.
    socket = sm.frame(centre, uvec(up=1.0), uvec(fwd=-1.0))
    wanted_world = socket @ b2.L(b2.STRAP_PROP).inverted()
    shield.parent = ctx.rig
    shield.parent_type = "BONE"
    shield.parent_bone = "spine_03"
    shield.matrix_parent_inverse = Matrix()
    shield.matrix_basis = sm.bone_tail(ctx, "spine_03").inverted() @ wanted_world
    bpy.context.view_layer.update()
    return shield, spear


def validate(ctx, poses, shield, spear, ladder, options):
    """Check all phases geometrically, without touching or resampling the body motion."""
    rows = []
    for phase, pose in enumerate(poses, start=1):
        b1.apply_pose(ctx, pose)
        socket = shield.matrix_world @ b2.L(b2.STRAP_PROP)
        long_axis = socket.to_3x3().col[2].normalized()
        front = socket.to_3x3().col[1].normalized()
        angle = math.degrees(long_axis.angle(uvec(up=1.0)))
        front_out = front.dot(uvec(fwd=-1.0))
        body_hits = vc.overlaps(ctx, shield)
        ladder_hits = b2.overlap_count(shield, ladder)
        shield_vertices, _ = b1.ac.world_mesh(shield)
        rows.append({"phase": phase, "long_axis_from_vertical_deg": round(angle, 2),
                     "painted_face_outward_dot": round(front_out, 3),
                     "shield_bottom_world_z_m": round(float(shield_vertices[:, 2].min()), 3),
                     "shield_top_world_z_m": round(float(shield_vertices[:, 2].max()), 3),
                     "shield_body_intersection_triangles": body_hits,
                     "shield_ladder_intersection_triangles": ladder_hits})
    report = {
        "schema": "hoplite_b4_ladder_art_candidate/1",
        "status": "offline review only; no gameplay ladder route or runtime atlas",
        "base_blend": str(OUTFIT.relative_to(ART.parent)),
        "base_blend_sha256": digest(OUTFIT),
        "body_motion": str(MOTION.relative_to(ART.parent)),
        "body_motion_sha256": digest(MOTION),
        "action": SOURCE_ACTION, "phases": PHASES, "facings": list(range(8)),
        "shield": {"name": SHIELD_NAME, "parent_bone": shield.parent_bone,
                   "back_fwd_m": options.back_fwd, "centre_z_m": options.centre_z,
                   "upright_limit_deg": MAX_UPRIGHT_DEG},
        "spear": {"name": SPEAR_NAME, "hidden_in_all_phases": spear.hide_render},
        "validation": rows,
    }
    STAGE.mkdir(parents=True, exist_ok=True)
    path = STAGE / "validation.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    problems = []
    for row in rows:
        if row["long_axis_from_vertical_deg"] > MAX_UPRIGHT_DEG:
            problems.append(f"phase {row['phase']}: shield long axis {row['long_axis_from_vertical_deg']} deg")
        if row["painted_face_outward_dot"] < 0.90:
            problems.append(f"phase {row['phase']}: shield face turned in")
        if row["shield_body_intersection_triangles"]:
            problems.append(f"phase {row['phase']}: shield/body intersection {row['shield_body_intersection_triangles']}")
        if row["shield_ladder_intersection_triangles"]:
            problems.append(f"phase {row['phase']}: shield/ladder intersection {row['shield_ladder_intersection_triangles']}")
    if not spear.hide_render:
        problems.append("spear unexpectedly visible")
    print("## validation", path)
    for issue in problems:
        print("## ISSUE", issue)
    assert not problems, f"{len(problems)} shield/kit validation issue(s)"
    return report


def main():
    options = args()
    assert Path(bpy.data.filepath).resolve() == OUTFIT.resolve(), "open the Hoplite outfit .blend read-only"
    assert MOTION.is_file(), f"missing approved shared motion: {MOTION}"
    ctx = b1.Ctx()
    assert ctx.uniform, "shared ladder body motion requires the uniform-scale rig"
    b2.attach_spear_to_palm(ctx)
    vc.left_power_grip(ctx)
    actions, _source = sm.load_actions(MOTION)
    poses = actions[SOURCE_ACTION]
    assert len(poses) == PHASES
    b1.apply_pose(ctx, poses[0])
    shield, spear = shield_on_spine(ctx, options.back_fwd, options.centre_z)
    ladder = sm.build_ladder(ctx)
    ladder.hide_render = True              # the game provides its own ladder
    report = validate(ctx, poses, shield, spear, ladder, options)
    if options.quick:
        print("## quick validation passed")
        return
    labels = [f"{i:02d}" for i in range(1, PHASES + 1)]
    manifest = b1.render_views(ctx, "ladder", poses, labels, views=FACINGS, tag="phase",
                               ppm={view: vc.PPM_GAME for view in FACINGS})
    for view in FACINGS:
        manifest["views"][view]["paths"] = [str(Path(path).relative_to(STAGE))
                                              for path in manifest["views"][view]["paths"]]
    result = {"schema": "hoplite_b4_ladder_review/1", "art": report["status"],
              "game_camera_px_per_m": vc.PPM_GAME, "render": "Blender Workbench, source outfit textures",
              "source_motion_sha256": report["body_motion_sha256"], "manifest": manifest}
    (STAGE / "frames.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("## rendered 96 native-scale review frames")


if __name__ == "__main__":
    main()
