"""Reproduce V2's frame-0 spear grip close-ups without editing its scene.

Use Blender 4.4 in background mode with the saved V2 blend as input. The
opposite-side diagnostic hides the shield only in that render so the right
hand can be seen; the saved model itself is never modified.
"""

from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend"
REVIEW = HERE / "review_v2"


def main():
    assert Path(bpy.data.filepath).resolve() == SOURCE.resolve()
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
    shield = bpy.data.objects["Byzantine_Left_Forearm_Shield"]
    band = bpy.data.objects["Shield_Leather_Forearm_Band"]
    action = bpy.data.actions["CANDIDATE_Byzantine_Walk_Carry_Mixed_V2"]
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(0)
    bpy.context.view_layer.update()

    camera = scene.camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.34
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    target = spear.matrix_world @ Vector((0, 0, 0.985))
    REVIEW.mkdir(exist_ok=True)
    for label, offset, hide_shield in (
        ("front", (0.0, -2.0, 0.25), False),
        ("wrist_side", (-2.0, 0.0, 0.20), False),
        ("finger_side", (2.0, 0.0, 0.15), True),
    ):
        shield.hide_render = band.hide_render = hide_shield
        camera.location = target + Vector(offset)
        camera.rotation_euler = (
            target - camera.location
        ).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / f"grip_audit_f00_{label}.png")
        bpy.ops.render.render(write_still=True)
        print("GRIP_AUDIT_STILL", scene.render.filepath)


if __name__ == "__main__":
    main()
