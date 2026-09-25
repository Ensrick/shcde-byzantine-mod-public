"""Render non-destructive spear placement candidates against the approved hand."""

from pathlib import Path

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
REVIEW = HERE / "review"
REVIEW.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
shield = bpy.data.objects["Byzantine_Left_Forearm_Shield"]
band = bpy.data.objects["Shield_Leather_Forearm_Band"]
scene.frame_set(16)
bpy.context.view_layer.update()
original = spear.matrix_world.copy()
camera = scene.camera
camera.data.type = "ORTHO"
camera.data.ortho_scale = 0.31
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

# World axes here: -Y points toward the hand's curled fingers; X is across
# the grasp. The source shaft is 4 cm behind the first knuckles.
candidates = {
    "source": (0.0, 0.0, 0.0),
    "palm_near": (0.011, -0.043, -0.006),
    "palm_mid": (0.011, -0.053, -0.006),
    "palm_safe": (0.011, -0.059, -0.006),
    "palm_final": (0.011, -0.061, -0.006),
    "palm_deep": (0.011, -0.063, -0.006),
}
for label, displacement in candidates.items():
    spear.matrix_world = Matrix.Translation(Vector(displacement)) @ original
    bpy.context.view_layer.update()
    center = spear.matrix_world @ Vector((0, 0, spear["grip_height_from_butt_m"]))
    print("CANDIDATE", label, "shaft_center", tuple(center))
    for view, offset, hide_shield in (
        ("front", (0.0, -2.0, 0.22), False),
        ("wrist_side", (-2.0, 0.0, 0.18), False),
        ("finger_side", (2.0, 0.0, 0.16), True),
        ("top", (0.0, -0.18, 2.0), True),
    ):
        shield.hide_render = band.hide_render = hide_shield
        camera.location = center + Vector(offset)
        camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / f"{label}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)

# Deliberately do not save a modified approved scene. These are diagnostics.
spear.matrix_world = original
