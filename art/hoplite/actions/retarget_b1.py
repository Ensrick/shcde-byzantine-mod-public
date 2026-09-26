"""Retarget the Stage B1 actions onto another base body with anim_cookbook.retarget_action.

Open the target base (for example the uniform-scale candidate) and run this script with the output
path after "--". It appends the plain shared body's rig and the named B1 actions from
Hoplite_B1_Actions.blend as the source, retargets every action onto the target's rig (rest-aligned,
world-space; root and pelvis translation scaled by leg length), leaves the finger bones unkeyed, and
saves a new file. The target base is never written.

  blender --background -t 2 --factory-startup --python-exit-code 1 <target base .blend> \
      --python art/hoplite/actions/retarget_b1.py -- <output .blend> [target rig name]
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

SOURCE = b1.ACTIONS / "Hoplite_B1_Actions.blend"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[0]).resolve()
    target = bpy.data.objects[argv[1] if len(argv) > 1 else b1.RIG]
    base = bpy.data.filepath
    assert out.resolve() != Path(base).resolve(), "write a new file, never the target base"
    with bpy.data.libraries.load(str(SOURCE), link=False) as (src, dst):
        dst.objects = [b1.RIG]
        dst.actions = [a for a in src.actions if a.startswith("Hoplite_B1_")]
    source = dst.objects[0]
    source.name = "B1_Source_Plain_Rig"
    bpy.context.scene.collection.objects.link(source)
    source.parent = None
    source.hide_render = True
    report = []
    for action in dst.actions:
        first, last = (int(round(v)) for v in action.frame_range)
        b1.ac.play(source, action)
        new = b1.ac.retarget_action(source, target, range(first, last + 1), action.name + "_Retargeted")
        bag = b1.ac.channelbag(new)
        for fc in list(bag.fcurves):
            if any(f'"{n}"' in fc.data_path for n in b1.FINGERS):
                bag.fcurves.remove(fc)
        new.use_fake_user = True
        # fingers are unkeyed, so each rig keeps its own hand pose; measure the body without them
        skip = ("root", "pelvis", "hand_l", "hand_r") + tuple(sorted(b1.FINGERS))
        single, worst = b1.ac.joint_direction_error(source, target, range(first, last + 1), skip=skip)
        report.append((new.name, last - first + 1, round(single, 3), round(worst, 3)))
    bpy.data.objects.remove(source, do_unlink=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, copy=True)
    for name, keys, single, worst in report:
        print(f"## {name}: {keys} frames, single-child {single} deg, worst {worst} deg")
    print("## saved", out)


if __name__ == "__main__":
    main()
