"""Read-only source-clip seam comparison; no scene files are written."""

import bpy
from pathlib import Path

rig = bpy.data.objects.get("PILOT_UAL1_Donor")
if rig is None:
    path = Path(__file__).resolve().parents[2] / "assets" / "UAL1_Standard.glb"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    rig = next(obj for obj in set(bpy.data.objects)-before if obj.type == "ARMATURE")
for name in ("Walk_Loop", "Walk_Formal_Loop", "Crouch_Fwd_Loop"):
    action = bpy.data.actions.get(name)
    if not action:
        continue
    end = round(action.frame_range[1])
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    samples = {}
    for frame in (0, 1, end-1, end):
        bpy.context.scene.frame_set(frame)
        samples[frame] = {bone: rig.pose.bones[bone].head.copy()
                          for bone in ("pelvis", "Head", "foot_l", "foot_r")}
    print("DONOR", name, "end", end)
    for bone in samples[0]:
        a, b = samples[end][bone]-samples[end-1][bone], samples[1][bone]-samples[0][bone]
        print(bone, "pose_close_m", round((samples[end][bone]-samples[0][bone]).length, 6),
              "velocity_jump_m_per_frame", round((b-a).length, 6),
              "jump_over_peak_step", round((b-a).length/max(a.length,b.length,1e-9), 3))
