"""Offline B4 relaxed-idle shield contact candidate; B3 and installed assets stay intact.

The hand's B3 poses are preserved. The shield tips gently about its lower rim
while being set down so the cupped fingers lie outside its surface. Its lower
edge is re-settled on the ground in the rest loop. The brief extra yaw at phase
9 prevents a one-phase contact during the transition.

From the repository root, with headless Blender 4.4:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
    art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
    --python art/hoplite/actions/b4_rest_shield.py
Then run: py -3 art/hoplite/actions/b4_rest_shield_sheet.py
Append ``-- quick`` to run checks and write action JSON without rendering.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402

SOURCE = b1.ACTIONS / "b3" / "rest.json"
DATA = b1.ACTIONS / "b4_rest_shield"
WORK = b1.ACTIONS / "_work" / "b4_rest_shield"
PHASES = tuple(range(1, 33))
REVIEW_PHASES = (1, 5, 7, 8, 9, 10, 11, 12, 13, 22, 32)
PITCH_DEG = -5.0
YAW_DEG = -10.0
PHASE_9_EXTRA_YAW_DEG = -5.0


def load_b3():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    action = data["actions"]["Hoplite_B3_Rest_Phases"]
    poses = [{name: (Quaternion(action["rotation_quaternion"][name][i]),
                     Vector(action["location"][name][i]) if name in action["location"] else Vector())
              for name in b1.BODY} for i in range(32)]
    mats = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in
            data["meta"]["objects_armature_space_4x4_row_major"][b2.SHIELD]]
    return poses, mats


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def local_verts_world(verts, mat):
    return verts @ np.array(mat.to_3x3()).T + np.array(mat.translation)


def adjusted_shield_frames(ctx, original):
    """Pivot about the mesh's lowest vertex; preserve its ground contact."""
    rig_to_world = ctx.rig.matrix_world
    verts = b2.local_verts(ctx.props[b2.SHIELD])
    out, angle_report = [], []
    for phase, mat in zip(PHASES, original):
        share = ease((phase - 5) / 3.0)  # no change through 5; full by 8
        pitch = PITCH_DEG * share
        yaw = YAW_DEG * share + (PHASE_9_EXTRA_YAW_DEG if phase == 9 else 0.0)
        world = rig_to_world @ mat
        strap = world @ b2.L(b2.STRAP_PROP)
        across, front = (strap.to_3x3().col[j].normalized() for j in (0, 1))
        co = local_verts_world(verts, world)
        pivot = Vector(co[int(np.argmin(co[:, 2]))])
        rotation = (Matrix.Rotation(math.radians(pitch), 4, across) @
                    Matrix.Rotation(math.radians(yaw), 4, front))
        changed = Matrix.Translation(pivot) @ rotation @ Matrix.Translation(-pivot) @ world
        if phase >= 12:
            low = float(local_verts_world(verts, changed)[:, 2].min())
            changed = Matrix.Translation((0.0, 0.0, b1.CONTACT_Z - low)) @ changed
        out.append(rig_to_world.inverted() @ changed)
        angle_report.append({"phase": phase, "pitch_deg": round(pitch, 3), "yaw_deg": round(yaw, 3)})
    return out, angle_report


def left_hand_mask(arms):
    """Exclude the forearm/strap contact: test the palm and all five digits."""
    groups = {g.index: g.name for g in arms.vertex_groups}
    mask = np.zeros(len(arms.data.vertices), dtype=bool)
    for v in arms.data.vertices:
        if not v.groups:
            continue
        name = groups[max(v.groups, key=lambda item: item.weight).group]
        mask[v.index] = name == "hand_l" or (name.endswith("_l") and any(
            digit in name.lower() for digit in ("thumb", "index", "middle", "ring", "pinky")))
    assert mask.sum() > 1000, "left-hand mesh mask unexpectedly empty"
    return mask


def geometry_checks(ctx, poses, frames):
    shield = ctx.props[b2.SHIELD]
    spear = ctx.props[b2.SPEAR]
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    hand = left_hand_mask(arms)
    body = [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"],
            b2.SLEEVE["r"]) + b2.INSIDE_HEAD]
    body.append(ctx.props[b1.HELMET])
    basis = shield.matrix_basis.copy()
    out = {"hand_shield_triangle_pairs": [], "nearest_hand_shield_mm": [], "shield_low_mm": [],
           "shield_body_triangle_pairs": [], "shield_spear_triangle_pairs": []}
    try:
        for pose, mat in zip(poses, frames):
            b1.apply_pose(ctx, pose)
            shield.matrix_world = ctx.rig.matrix_world @ mat
            bpy.context.view_layer.update()
            out["hand_shield_triangle_pairs"].append(b2.overlap_count(shield, arms, hand))
            co_s, tri_s = b1.ac.world_mesh(shield)
            co_h, _ = b1.ac.world_mesh(arms)
            tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
            nearest = min(tree.find_nearest(Vector(co_h[j]))[3] for j in np.where(hand)[0])
            out["nearest_hand_shield_mm"].append(round(nearest * 1000, 1))
            out["shield_low_mm"].append(round((float(co_s[:, 2].min()) - b1.GROUND_Z) * 1000, 1))
            out["shield_body_triangle_pairs"].append(sum(b2.overlap_count(shield, o) for o in body))
            out["shield_spear_triangle_pairs"].append(b2.overlap_count(shield, spear))
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    return out


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the approved uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    poses, original = load_b3()
    adjusted, angles = adjusted_shield_frames(ctx, original)
    old = geometry_checks(ctx, poses, original)
    new = geometry_checks(ctx, poses, adjusted)
    assert max(new["hand_shield_triangle_pairs"]) == 0, new["hand_shield_triangle_pairs"]
    assert all(abs(low - (b1.CONTACT_Z - b1.GROUND_Z) * 1000) <= 0.2
               for low in new["shield_low_mm"][11:]), new["shield_low_mm"][11:]
    print("## hand/shield old", old["hand_shield_triangle_pairs"], flush=True)
    print("## hand/shield new", new["hand_shield_triangle_pairs"], flush=True)
    print("## shield/body old", old["shield_body_triangle_pairs"], flush=True)
    print("## shield/body new", new["shield_body_triangle_pairs"], flush=True)
    print("## shield/spear new", new["shield_spear_triangle_pairs"], flush=True)

    b1.DATA = b2.DATA = DATA
    b1.WORK = b2.WORK = WORK
    meta = {
        "source": SOURCE.relative_to(b1.ART.parent).as_posix(),
        "protected": "B3 body, clothing, spear, and both hands and their digits unchanged",
        "method": "small shield pivot about its bottom edge, then settle to ground from phase 12",
        "angles": angles,
        "checks": {"baseline": old, "candidate": new,
                   "left_elbow_path": b3.elbow_path(ctx, poses, "l", cyclic=False),
                   "phase32_vs_12_deg": b1.pose_angle(poses[11], poses[31])},
        "objects_armature_space_4x4_row_major": {
            ctx.props[b2.SHIELD].name: [[round(v, 6) for row in m for v in row] for m in adjusted]},
    }
    path = b2.save_state("rest", {"Hoplite_B4_Rest_Shield_Phases": (list(PHASES), poses)}, meta)
    # B1's JSON serializer normalizes accumulated donor quaternions slightly.
    # Keep the approved B3 body rows exactly, because the only intended change
    # in this candidate is the separate shield-object matrix track.
    candidate = json.loads(path.read_text(encoding="utf-8"))
    source_action = json.loads(SOURCE.read_text(encoding="utf-8"))["actions"]["Hoplite_B3_Rest_Phases"]
    candidate["actions"]["Hoplite_B4_Rest_Shield_Phases"] = source_action
    path.write_text(json.dumps(candidate, indent=1), encoding="utf-8")
    if "quick" in sys.argv:
        return

    ppm = b2.game_ppm(ctx, b1.references(ctx)["guard_pose"])
    extras = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: adjusted})

    def review_hook(i):
        extras(REVIEW_PHASES[i] - 1)

    views = ("3q",) + tuple(f"g{i}" for i in range(8))
    block = b1.render_views(ctx, "rest", [poses[i - 1] for i in REVIEW_PHASES],
                            [str(i) for i in REVIEW_PHASES], views=views, tag="contact",
                            ppm={f"g{i}": ppm for i in range(8)}, hook=review_hook)
    b1.write_render_manifest("rest", [block], {
        "title": "Hoplite B4 relaxed-idle shield contact, eight native facings",
        "notes": ["Selected phases show lowering, contact and the settled loop.",
                  "Body and hand poses are byte-for-byte inherited from B3."],
        "per_row": len(REVIEW_PHASES)})
    sequence = [(p - 1, 3) for p in list(range(3, 16)) + [14, 13, 12] + list(range(12, 18))
                + [17, 17] + list(range(18, 28)) + [27] * 3 + list(range(28, 33)) + [32] * 34
                + list(range(12, 0, -1))]
    b1.PPM["mp4"] = 200.0
    b1.render_mp4(ctx, "rest", poses, sequence, loops=1, name="b4_rest_shield", hook=extras)
    extras.restore()


if __name__ == "__main__":
    main()
