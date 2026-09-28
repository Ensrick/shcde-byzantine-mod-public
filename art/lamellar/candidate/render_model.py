"""Render the Vanguard's lamellar as a standalone armoury inventory object.

Open art/vanguard/Vanguard_Actions.blend before this script. Nothing is saved to
the .blend. The camera and studio lights are local to this run; no game assets
or UI atlas are written.
"""

import math
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
OUT = HERE / "_work" / "lamellar_raw.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

VISIBLE = {
    "Sol_Lamellar_Coat",
    "Sol_Lamellar_Plates",
    "Byzantine_Mail_Gorget",
}

# The inventory item is a torso garment. Put its source rig in its rest pose so
# both shoulders are level. Keep the armature present for the mesh modifiers.
for obj in bpy.data.objects:
    if obj.type == "ARMATURE":
        obj.data.pose_position = "REST"
    obj.hide_render = obj.name not in VISIBLE

# Use the actual Vanguard materials and shapes. Only icon-specific lighting is
# applied; this does not recolour the unit or write the source file.
for name in ("Sol_Lamellar_Light", "Sol_Lamellar_Dark"):
    mat = bpy.data.materials[name]
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Metallic"].default_value = 0.58
    node.inputs["Roughness"].default_value = 0.49
    original = node.inputs["Base Color"].default_value
    node.inputs["Base Color"].default_value = tuple(original[i] * 0.49 for i in range(3)) + (1.0,)

undercoat = bpy.data.materials["Sol_Lamellar_Undercoat"]
undercoat_node = next(n for n in undercoat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
undercoat_node.inputs["Base Color"].default_value = (0.22, 0.14, 0.09, 1)
undercoat_node.inputs["Metallic"].default_value = 0.0

# The body source has no freestanding shoulders: on a unit, those are its
# animated sleeves. Small icon-only lamellar lappets widen the silhouette
# without showing detached arms in the armoury inventory picture.
for side in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8,
                                         location=(side * 0.235, -0.015, 1.255))
    backing = bpy.context.object
    backing.name = f"LamellarIconShoulderBacking_{side}"
    backing.scale = (0.085, 0.09, 0.065)
    backing.data.materials.append(undercoat)
    for row in range(2):
        bpy.ops.mesh.primitive_cube_add(location=(side * (0.245 + 0.015 * row),
                                              -0.065, 1.280 - 0.058 * row))
        plate = bpy.context.object
        plate.name = f"LamellarIconShoulderPlate_{side}_{row}"
        plate.scale = (0.082 - 0.008 * row, 0.07, 0.015)
        plate.rotation_euler.y = side * (0.16 + 0.16 * row)
        plate.data.materials.append(bpy.data.materials[
            "Sol_Lamellar_Light" if row % 2 == 0 else "Sol_Lamellar_Dark"])
        bevel = plate.modifiers.new("soft_plate_edges", "BEVEL")
        bevel.width = 0.008
        bevel.segments = 2
        plate.modifiers.new("weighted_normals", "WEIGHTED_NORMAL")

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = str(OUT)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
scene.world.color = (0.22, 0.22, 0.22)
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.35, 0.36, 0.39, 1)
scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.65

target = Vector((0.0, -0.015, 1.085))
cam_data = bpy.data.cameras.new("LamellarInventoryCamera")
cam = bpy.data.objects.new("LamellarInventoryCamera", cam_data)
scene.collection.objects.link(cam)
cam.location = (0.92, -4.0, 2.57)
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.80
scene.camera = cam


def area(name, location, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


area("InventoryKey", (-2.4, -3.2, 4.2), 230, 2.4, (1.00, 0.93, 0.83))
area("InventoryFill", (2.6, -2.4, 2.5), 110, 2.5, (0.88, 0.93, 1.00))
area("InventoryRim", (0.7, 2.5, 3.1), 90, 2.0, (1.00, 0.92, 0.80))

scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.render.render(write_still=True)
print(f"LAMELLAR_RAW={OUT}")
