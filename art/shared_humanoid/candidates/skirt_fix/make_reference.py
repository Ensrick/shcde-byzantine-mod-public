"""Write reference_solves.json: B2 body poses with the skirt as solved on this folder's candidate.

  blender --background -t 2 --factory-startup --python-exit-code 1 <this folder>/Byzantine_Spearman_SkirtFix_CANDIDATE.blend \
      --python <this folder>/make_reference.py

skirt_rig.verify(rig) puts each pose on another integration's rig, solves it there and compares the
skirt bones with these. The poses come from out/poses.npz (build_poses.py: the validated B2 states on
the base, fingers at the base's saved pose) and cover the fit (idle, walk), the drape with push and
relax (melee, dig, sit, crouch) and the ground (lying).
"""

import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

PICKS = (("idle_phases", 1), ("walk_phases", 4), ("melee", 5), ("melee_up", 8), ("dig", 8), ("sit", 7),
         ("sit", 20), ("death_back", 7), ("death_back", 20), ("death_forward", 20))


def main():
    assert Path(bpy.data.filepath).resolve() == sf.CANDIDATE.resolve(), bpy.data.filepath
    rig = bpy.data.objects[sf.RIG]
    poses, meta = sf.load_poses()
    names = sf.body_bones(rig)
    poses_out = []
    for state, frame in PICKS:
        pnames, frames, info = poses[state]
        assert pnames == names, "poses.npz was built on another bone list"
        arr = frames[info["frames"].index(frame)]
        sf.apply_pose_array(rig, names, arr)
        sr.solve(rig)
        poses_out.append({"name": f"{state} frame {frame}", "state": state, "frame": frame,
                          "source": info["source"], "body": arr.tolist(), "skirt": sr.capture(rig).tolist()})
    sf.reset_pose(rig)
    sr.reset(rig)
    data = {"schema": "skirt_rig_reference/1",
            "what": "B2 body poses (bones: quaternion wxyz + location, scale 1) and the skirt bones as "
                    "skirt_rig.solve() posed them on the candidate (location, quaternion wxyz, scale)",
            "made_on": sf.rel(sf.CANDIDATE), "candidate_sha256": sf.sha256(sf.CANDIDATE),
            "poses_npz": {"base_sha256": meta["base_sha256"], "sources": meta["sources"]},
            "skirt_rig_version": sr.VERSION, "blender": bpy.app.version_string, "tolerance": sr.TOLERANCE,
            "bones": names, "skirt_bones": sr.all_seg_names(), "poses": poses_out}
    text = json.dumps(data, indent=1)
    # one line per bone row
    text = re.sub(r"\[\s+([-+0-9.eE,\s]+?)\s+\]", lambda m: "[" + ", ".join(v.strip() for v in m.group(1).split(",")) + "]", text)
    sr.REFERENCE.write_text(text + "\n", encoding="utf-8")
    check = json.loads(sr.REFERENCE.read_text(encoding="utf-8"))
    assert all(np.array_equal(np.array(a["skirt"]), np.array(b["skirt"])) for a, b in zip(check["poses"], poses_out))
    sf.log("wrote", sr.REFERENCE, len(poses_out), "poses")


main()
