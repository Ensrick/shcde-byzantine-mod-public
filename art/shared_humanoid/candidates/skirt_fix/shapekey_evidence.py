"""Option 2 evidence: could corrective shape keys driven by the thigh angles do this job?

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/skirt_fix/Byzantine_Spearman_SkirtFix_CANDIDATE.blend \
      --python <this folder>/shapekey_evidence.py

A shape key driven by the thigh angles is a fixed offset of the skirt in the pelvis's frame for each
thigh pose. This finds pairs of validation frames whose thighs are within 10 deg of each other relative
to the pelvis (both legs) but whose pelvis tilt from standing differs by 30 deg or more, and measures how
far apart the solved skirt shapes are in the pelvis's frame. For any such pair a thigh-driven key must be
wrong by at least half that distance in one of the two frames. It also counts the frames whose solved
skirt touches the ground, which a key cannot know about. Writes out/shapekey_evidence.json.
"""

import itertools
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

STATES = ("idle", "walk", "death_back", "death_forward", "sit", "sit_loop", "dig", "celebrate", "melee",
          "dig_phases", "celebrate_phases")
THIGH_TOL_DEG, TILT_GAP_DEG = 10.0, 30.0


def main():
    O = bpy.data.objects
    rig, body = O[sf.RIG], O[sf.BODY]
    poses, _meta = sf.load_poses()
    names = next(iter(poses.values()))[0]
    skirt = sr.skirt_vertices(body)
    rows = []
    for state in STATES:
        for i, arr in enumerate(poses[state][1]):
            sf.apply_pose_array(rig, names, arr)
            dg = sr.solve(rig)
            pel = rig.matrix_world @ rig.pose.bones["pelvis"].matrix
            inv = np.array(pel.inverted())
            co = sf.world_co(body)[skirt]
            local = co @ inv[:3, :3].T + inv[:3, 3]
            q = {t: rig.pose.bones[t].matrix_basis.to_quaternion() for t in ("thigh_l", "thigh_r")}
            touching = float(co[:, 2].min()) < sf.GROUND_Z + 0.004
            rows.append((state, i, q, dg["pelvis_tilt_deg"], local, touching))
    pairs = []
    for a, b in itertools.combinations(range(len(rows)), 2):
        ra, rb = rows[a], rows[b]
        dq = max(math.degrees(ra[2][t].rotation_difference(rb[2][t]).angle) for t in ("thigh_l", "thigh_r"))
        dq = min(dq, 360.0 - dq)
        if dq <= THIGH_TOL_DEG and abs(ra[3] - rb[3]) >= TILT_GAP_DEG:
            d = float(np.linalg.norm(ra[4] - rb[4], axis=1).max())
            pairs.append({"a": f"{ra[0]} {ra[1]}", "b": f"{rb[0]} {rb[1]}", "thigh_diff_deg": round(dq, 1),
                          "tilt_a_deg": round(ra[3], 1), "tilt_b_deg": round(rb[3], 1),
                          "skirt_shape_diff_mm": round(d * 1000, 1)})
    pairs.sort(key=lambda p: -p["skirt_shape_diff_mm"])
    out = {"what": " ".join(__doc__.split("\n\n")[2].split()), "thigh_tolerance_deg": THIGH_TOL_DEG,
           "tilt_gap_deg": TILT_GAP_DEG, "frames": len(rows), "pairs_found": len(pairs),
           "min_error_of_any_thigh_driven_key_mm": round(pairs[0]["skirt_shape_diff_mm"] / 2, 1) if pairs else None,
           "worst_pairs": pairs[:8],
           "frames_touching_ground": sum(1 for r in rows if r[5]),
           "frames_touching_ground_by_state": {s: sum(1 for r in rows if r[0] == s and r[5]) for s in STATES}}
    sf.write_json(sf.OUT / "shapekey_evidence.json", out)
    sf.log("pairs", len(pairs), "worst", pairs[:3])
    sf.log("touching ground", out["frames_touching_ground"], out["frames_touching_ground_by_state"])


main()
