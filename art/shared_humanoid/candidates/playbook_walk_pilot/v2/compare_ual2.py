"""Read-only seam test of UAL2's walk clips; no scene file is saved."""

from pathlib import Path
import bpy

source = Path(__file__).resolve().parents[3] / "assets" / "UAL2_Standard.glb"
assert source.is_file(), source
old = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(source))
rig = next(obj for obj in set(bpy.data.objects)-old if obj.type == "ARMATURE")
for action in bpy.data.actions:
    if "Walk" not in action.name:
        continue
    start, end = map(round, action.frame_range)
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    samples = {}
    for f in (start,start+1,end-1,end):
        bpy.context.scene.frame_set(f)
        samples[f] = {n: rig.pose.bones[n].head.copy() for n in ("pelvis","Head","foot_l","foot_r")}
    print("CLIP", action.name, start, end)
    for n in samples[start]:
        u = samples[end][n]-samples[end-1][n]
        v = samples[start+1][n]-samples[start][n]
        print(n, "close_m",round((samples[end][n]-samples[start][n]).length,5),
              "velocity_jump",round((v-u).length,5),
              "jump_over_peak",round((v-u).length/max(v.length,u.length,1e-9),3))
