"""Private Kenchoo proof: compare existing vertex colour with UV albedo."""

from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROOF = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
OUT = HERE / "review"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(PROOF))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.render.resolution_x = scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.camera = bpy.data.objects["Composite_Native_Camera"]
rig = bpy.data.objects["AnimalArmature"]
rig.animation_data_create().action = bpy.data.actions["Kenchoo_Proof_Walk_Registered"]
scene.frame_set(8)
mat = bpy.data.objects["Kenchoo_Body_CC0_Gaits_PROOF"].data.materials[0]
factor = mat.node_tree.nodes["Mix"].inputs["Factor"]
for name, value in (("vertex_colour", 1.0), ("uv_albedo", 0.0)):
    factor.default_value = value
    scene.render.filepath = str(OUT / f"material_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("MATERIAL_PREVIEW", name, scene.render.filepath)
