"""Assemble every Stage B1 state (b1/*.json) into named actions in Hoplite_B1_Actions.blend.

Opens the plain shared body, writes each saved action onto its rig as a named action with a fake
user (finger bones are not keyed; they keep the base's source hand pose), and saves a separate file
next to this script. The base file is never written.

Run from the repository root, after the build_<state>.py scripts:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/assemble_b1.py
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

OUT = b1.ACTIONS / "Hoplite_B1_Actions.blend"
ORDER = ["idle", "walk", "melee", "death_back", "death_forward", "sit", "dig", "celebrate"]


def poses_from(entry):
    rot, loc = entry["rotation_quaternion"], entry["location"]
    count = len(entry["frames"])
    return [{n: (Quaternion(rot[n][i]), Vector(loc[n][i]) if n in b1.MOVE else Vector((0.0, 0.0, 0.0)))
             for n in b1.BODY} for i in range(count)]


def main():
    base = bpy.data.filepath
    ctx = b1.Ctx()
    made = []
    for state in ORDER:
        data = json.loads((b1.DATA / f"{state}.json").read_text(encoding="utf-8"))
        for name, entry in data["actions"].items():
            action = b1.write_action(ctx, name, entry["frames"], poses_from(entry))
            action["hoplite_b1_state"] = state
            made.append((name, len(entry["frames"])))
    idle = bpy.data.actions["Hoplite_B1_Idle_Phases"]
    b1.ac.play(ctx.rig, idle)
    ctx.scene.frame_start, ctx.scene.frame_end = 1, 30
    ctx.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True, copy=True)
    assert bpy.data.filepath == base, "the base file must stay the open file"
    for name, keys in made:
        print(f"## action {name}: {keys} keys")
    print("## saved", OUT)


if __name__ == "__main__":
    main()
