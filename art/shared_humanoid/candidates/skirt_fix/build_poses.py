"""Put every validation state on the uniform-scale base and cache it in out/poses.npz.

  blender --background -t 2 --factory-startup --python-exit-code 1 <BASE .blend> \
      --python <this folder>/build_poses.py

The states are hoplite-actions' B2 builds (art/hoplite/actions/b2/*.json), keyed on this same base:
their local rotations (and the root and pelvis locations) are applied as they are, and the bones B2
does not key (the fingers) keep the file's saved pose, as in the B2 builders. B2 already lifts the body
off the ground; this only records the lowest solid point of each state as a check.
"""

import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

T0 = time.time()


def main():
    assert Path(bpy.data.filepath).resolve() == sf.BASE.resolve(), bpy.data.filepath
    rig = bpy.data.objects[sf.RIG]
    assert rig.animation_data is None or rig.animation_data.action is None
    names = sf.body_bones(rig)
    held = sf.pose_array(rig, names)             # the file's saved pose (fingers keep it)
    body = bpy.data.objects[sf.BODY]
    solid_mask = np.ones(len(body.data.vertices), dtype=bool)
    solid_mask[sr.skirt_vertices(body)] = False
    solids = [(o, solid_mask if o.name == sf.BODY else None) for o in sf.solid_meshes(rig)]
    out = {"bone_names": np.array(names)}
    sources = {}
    meta = {"base": sf.rel(sf.BASE), "base_sha256": sf.sha256(sf.BASE), "sources": sources, "states": {}}
    for state, (file_name, action, loop) in sf.STATES.items():
        path = sf.B2_DIR / file_name
        data = json.loads(path.read_text(encoding="utf-8"))
        assert Path(data["base"]).name == sf.BASE.name, (file_name, data["base"])
        sources[file_name] = {"sha256": sf.sha256(path), "schema": data["schema"]}
        act = data["actions"][action]
        rot, loc = act["rotation_quaternion"], act["location"]
        poses, lowest = [], []
        for i in range(len(act["frames"])):
            arr = held.copy()
            for j, n in enumerate(names):
                if n in rot:
                    arr[j, :4] = rot[n][i]
                if n in loc:
                    arr[j, 4:] = loc[n][i]
            poses.append(arr)
            sf.apply_pose_array(rig, names, arr)
            lowest.append(min(float((sf.world_co(o)[m] if m is not None else sf.world_co(o))[:, 2].min())
                              for o, m in solids))
        out[f"{state}::pose"] = np.array(poses)
        meta["states"][state] = {"source": f"B2 {action} ({file_name})", "frames": act["frames"],
                                 "count": len(poses), "loop": loop,
                                 "solid_lowest_mm": round((min(lowest) - sf.GROUND_Z) * 1000, 1)}
        sf.log(state, len(poses), "poses, lowest solid", meta["states"][state]["solid_lowest_mm"], "mm",
               f"{time.time() - T0:.0f} s")
    sf.reset_pose(rig)
    sf.OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(sf.OUT / "poses.npz", **out)
    sf.write_json(sf.OUT / "poses.json", meta)
    sf.log("saved", sf.OUT / "poses.npz", f"{time.time() - T0:.0f} s")


main()
