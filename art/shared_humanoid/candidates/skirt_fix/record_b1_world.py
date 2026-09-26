"""Record hoplite-actions' B1 poses as world bone frames (read-only on both inputs).

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python <this folder>/record_b1_world.py

The B1 builders (art/hoplite/actions/build_*.py) key local rotations for the rig in
shared_humanoid.blend, whose rest pose is the T-pose under the (1, 1, 0.9) height parent. Those
local values do not fit the uniform-scale candidate, whose rest pose is the standing pose. This
script applies every saved B1 frame to the rig it was made for and writes the world matrix of every
bone (sheared, as the old rig shows it) to out/b1_world.npz, for sf_lib.world_match().
"""

import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
B1 = ART / "hoplite" / "actions" / "b1"
OUT = HERE / "out"
RIG = "Shared_Humanoid_CC0_Rig"
MOVE = ("root", "pelvis")


def main():
    assert Path(bpy.data.filepath).name == "shared_humanoid.blend", bpy.data.filepath
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    scene.frame_set(scene.frame_current)
    # b1_common.Ctx: fingers hold the file's saved source pose; they are never keyed.
    held = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
    ad = rig.animation_data_create()
    ad.action = None
    for track in ad.nla_tracks:
        track.mute = True
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    names = [b.name for b in rig.data.bones]
    lengths = np.array([rig.data.bones[n].length for n in names])
    out, meta = {"bone_names": np.array(names), "bone_lengths": lengths}, {"sources": {}, "actions": {}}
    W = rig.matrix_world.copy()
    meta["rig_world"] = [list(r) for r in W]
    for path in sorted(B1.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        meta["sources"][path.name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                      "base": data["base"], "schema": data["schema"]}
        for name, act in data["actions"].items():
            rot, loc = act["rotation_quaternion"], act["location"]
            count = len(act["frames"])
            mats = np.zeros((count, len(names), 4, 4))
            for i in range(count):
                for pb in rig.pose.bones:
                    pb.rotation_quaternion = rot[pb.name][i] if pb.name in rot else held[pb.name]
                    pb.location = loc[pb.name][i] if pb.name in loc else (0.0, 0.0, 0.0)
                    pb.scale = (1.0, 1.0, 1.0)
                bpy.context.view_layer.update()
                for j, n in enumerate(names):
                    mats[i, j] = np.array(W @ rig.pose.bones[n].matrix)
            out[f"{name}::world"] = mats
            out[f"{name}::frames"] = np.array(act["frames"], dtype=float)
            meta["actions"][name] = {"state": data["state"], "frames": count, "source": path.name}
            print("## recorded", name, count, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "b1_world.npz", **out)
    (OUT / "b1_world.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("## saved", OUT / "b1_world.npz")


main()
