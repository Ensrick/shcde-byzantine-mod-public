"""Static, reversible Naminoff gear over Kenchoo horse proof in headless Blender.

Source archives remain in Downloads; all derived files remain in this folder's
ignored _work. Nothing in the Cataphract, Border Rider, or installed game moves.
"""

from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
WORK.mkdir(exist_ok=True)
BARE_ZIP = Path.home() / "Downloads" / "horse.zip"
GEAR_ZIP = Path.home() / "Downloads" / "armored-horse.zip"


def extract():
    with ZipFile(BARE_ZIP) as archive:
        glb = WORK / "horse.glb"
        glb.write_bytes(archive.read("source/horse.glb"))
    with ZipFile(GEAR_ZIP) as outer:
        with ZipFile(BytesIO(outer.read("source/model.zip"))) as inner:
            dae = WORK / "model.dae"
            dae.write_bytes(inner.read("model/model.dae"))
        texture_dir = WORK / "textures"
        texture_dir.mkdir(exist_ok=True)
        for name in outer.namelist():
            if name.startswith("textures/") and name.endswith("_albedo.jpeg"):
                (texture_dir / Path(name).name).write_bytes(outer.read(name))
    return glb, dae


def bounds(objs):
    xyz = [o.matrix_world @ Vector(corner) for o in objs for corner in o.bound_box]
    return [(min(p[k] for p in xyz), max(p[k] for p in xyz)) for k in range(3)]


def original_albedo():
    for mat in bpy.data.materials:
        file = WORK / "textures" / f"{mat.name}_albedo.jpeg"
        if not file.is_file():
            continue
        mat.use_nodes = True
        node = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if node is None:
            continue
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(file), check_existing=True)
        tex.label = "Unmodified Naminoff albedo"
        mat.node_tree.links.new(tex.outputs["Color"], node.inputs["Base Color"])
        node.inputs["Roughness"].default_value = 0.68


def nearest_surface_distances(body, gear):
    # This is a geometric diagnostic, not a collision or penetration proof.
    body.data.calc_loop_triangles()
    points = [body.matrix_world @ v.co for v in body.data.vertices]
    faces = [list(t.vertices) for t in body.data.loop_triangles]
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
    report = {}
    for piece in gear:
        distances = []
        for v in piece.data.vertices:
            _p, _normal, _tri, d = tree.find_nearest(piece.matrix_world @ v.co)
            distances.append(d)
        distances.sort()
        report[piece.name] = {
            "vertices": len(distances),
            "distance_to_bare_surface_median_m": round(distances[len(distances) // 2], 4),
            "distance_to_bare_surface_p95_m": round(distances[int(len(distances) * 0.95)], 4),
            "distance_to_bare_surface_max_m": round(distances[-1], 4),
        }
    return report


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.film_transparent = True
    scene.render.resolution_x = 850
    scene.render.resolution_y = 700
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Review_Ambient")
    scene.world.color = (0.36, 0.36, 0.36)
    for label, xyz, power, size in (
        ("Key", (1.5, -3.5, 6.0), 1050, 4),
        ("Fill", (-4.0, -0.2, 4.0), 700, 5),
        ("Rim", (2.0, 4.0, 5.0), 1100, 4),
    ):
        data = bpy.data.lights.new(label, "AREA")
        data.energy = power
        data.shape = "DISK"
        data.size = size
        obj = bpy.data.objects.new(label, data)
        scene.collection.objects.link(obj)
        obj.location = xyz
    camera_data = bpy.data.cameras.new("Review_Camera")
    camera = bpy.data.objects.new("Review_Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 3.3
    return camera


def main():
    glb, dae = extract()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    bare_objects = list(bpy.context.selected_objects)
    body = bpy.data.objects["Object_2"]
    body.name = "Kenchoo_Bare_Body"
    rig = bpy.data.objects["Horse-rig"]
    rig.data.pose_position = "REST"
    for obj in bare_objects:
        if obj.type == "MESH":
            obj.name = "Kenchoo_Bare_Body" if obj is body else "Kenchoo_" + obj.name
    bpy.context.view_layer.update()
    bare_bbox = bounds([body])

    bpy.ops.wm.collada_import(filepath=str(dae))
    original_albedo()
    parts = sorted((o for o in bpy.context.selected_objects if o.type == "MESH"), key=lambda o: o.name)
    if len(parts) != 9:
        raise RuntimeError(f"Expected nine Naminoff meshes, found {len(parts)}")
    armored_body = parts[0]
    source_bbox = bounds([armored_body])

    # Solve axis scale/translation from body-only boxes, not the ornaments.
    # Both animals already face negative Y. This is a static anatomical first fit.
    scale = [(dst[1] - dst[0]) / (src[1] - src[0]) for dst, src in zip(bare_bbox, source_bbox)]
    offset = [bare_bbox[k][0] - scale[k] * source_bbox[k][0] for k in range(3)]
    for i, obj in enumerate(parts):
        obj.name = f"Naminoff_{'Body_Reference' if i == 0 else f'Gear_{i:02d}'}"
        obj.data.transform(obj.matrix_world)
        obj.matrix_world.identity()
        for v in obj.data.vertices:
            v.co = tuple(scale[k] * v.co[k] + offset[k] for k in range(3))
        obj.hide_render = i == 0
    bpy.context.view_layer.update()

    gear = parts[1:]
    report = {
        "purpose": "Static fit of Naminoff gear over Kenchoo body; no rig transfer or production integration",
        "bare_bbox_m": bare_bbox,
        "armored_reference_bbox_m": source_bbox,
        "scale_xyz": scale,
        "offset_xyz_m": offset,
        "gear": nearest_surface_distances(body, gear),
    }
    (WORK / "fit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    camera = setup_render()
    target = Vector((0, -0.2, 0.95))
    scene = bpy.context.scene
    for view, vector in (("side", (4.5, 0, 1.0)), ("three_quarter", (3.5, -4.2, 2.3))):
        camera.location = target + Vector(vector)
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        for variant, show_gear in (("bare", False), ("geared", True)):
            for obj in gear:
                obj.hide_render = not show_gear
            scene.render.filepath = str(WORK / f"{view}_{variant}.png")
            bpy.ops.render.render(write_still=True)
    for obj in gear:
        obj.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "kenchoo_with_naminoff_gear.blend"), compress=True)
    print("FIT_REPORT", WORK / "fit_report.json")


if __name__ == "__main__":
    main()
