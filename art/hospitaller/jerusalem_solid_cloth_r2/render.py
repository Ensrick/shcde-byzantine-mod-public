"""Material-only Jerusalem R2, retaining the reviewed source geometry and pose."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import material


base, foot, mounted, palette, output = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:][:5]]
output.mkdir(parents=True, exist_ok=False)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
native = {r["index"]: tuple(r["rgb"]) for r in json.loads(palette.read_text())["colours"]}
inputs = [base, palette, mounted] + [foot/("jerusalem_"+team+"_foot.blend") for team in ("blue", "red", "black")]
input_hashes = {p.name: sha(p) for p in inputs}
expected = json.loads((material.ROOT/"art/hospitaller/mounted_lance_r1/manifest.json").read_text())
assert sha(base) == expected["inputs"][0]["sha256"]
assert sha(palette) == expected["inputs"][3]["sha256"]
for p in inputs[2:]:
    assert sha(p) == next(r["sha256"] for r in expected["candidates"] if r["private_name"].endswith(p.name))


def protected(scene):
    geometry = {}
    poses = {}
    for obj in scene.objects:
        if obj.type == "MESH":
            co = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
            obj.data.vertices.foreach_get("co", co)
            indices = np.empty(len(obj.data.loops), dtype=np.int32)
            obj.data.loops.foreach_get("vertex_index", indices)
            geometry[obj.name] = hashlib.sha256(co.tobytes()+indices.tobytes()).hexdigest()
        elif obj.type == "ARMATURE":
            poses[obj.name] = {b.name: np.array(b.matrix) for b in obj.pose.bones}
    return geometry, poses


def render(scene, name, angle, is_mount, native_size=False, close=False):
    size = 384 if native_size else 640
    scene.render.resolution_x = scene.render.resolution_y = size
    direction = Vector((math.sin(angle), -math.cos(angle), 1/math.sqrt(3))).normalized()
    target = Vector((0, -.25, (1.3 if close else 1.85) if is_mount else 2.7))
    scene.camera.location = target + direction*18
    scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = (2.85 if close else 4.5) if is_mount else 6.2
    if native_size:
        scene.camera.data.ortho_scale = 384/20.55307408667557
    scene.render.filepath = str(output/(name+".png"))
    bpy.ops.render.render(write_still=True)


rows = []
for team, index, source, is_mount in [(t, i, foot/("jerusalem_"+t+"_foot.blend"), False)
                                     for t, i in (("blue",2), ("red",1), ("black",6))] + [("blue",2,mounted,True)]:
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    scene.frame_set(scene.frame_current)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "CUDA"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 96
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    geometry, poses = protected(scene)
    prefix = ("mounted_" if is_mount else "foot_") + team
    for view, angle in (("front",0), ("quarter",.72 if is_mount else .7), ("rear",math.pi)):
        render(scene, prefix+"_before_"+view, angle, is_mount)
    emblem = bpy.data.images["Mounted jerusalem own emblem"]
    names = ["Hospitaller Body trial texture", "Hospitaller tabard cloth mantle", "Hospitaller tabard cloth cape"]
    with bpy.data.libraries.load(str(base), link=False) as (available, appended):
        assert all(n in available.materials for n in names)
        appended.materials = names
    bases = dict(zip(("Body", "Hospitaller shoulder mantle | baked display", "Hospitaller back cape | baked display"), appended.materials))
    mask_image = next(n.image for n in bases["Body"].node_tree.nodes if n.type == "TEX_IMAGE" and n.image
                      and "cloth UV mask candidate" in n.image.name)
    white_image = bases["Body"].node_tree.nodes["Image Texture"].image
    dye, recipe = material.deep_image(white_image, mask_image, native[index], team=="black")
    for name, donor in bases.items():
        obj = bpy.data.objects[name]
        obj.data.materials[0] = material.rider(donor, native[index], dye, emblem, obj.data.uv_layers[0].name, name=="Body")
    if is_mount:
        panels = [bpy.data.objects[n] for n in ("Mounted front cloth caparison", "Mounted rear cloth caparison")]
        original_kit = panels[0].data.materials[0]
        kit = material.kit(original_kit, native[index], False, emblem)
        for obj in scene.objects:
            if obj.type == "MESH":
                for slot in obj.material_slots:
                    if slot.material == original_kit:
                        slot.material = kit
    views = (("front",0), ("left",math.pi/2), ("rear",math.pi), ("right",-math.pi/2),
             ("quarter",.72), ("opposite",-.72)) if is_mount else (("front",0), ("quarter",.7), ("side",math.pi/2), ("rear",math.pi))
    for view, angle in views:
        render(scene, prefix+"_"+view, angle, is_mount)
    if is_mount:
        render(scene, prefix+"_close", .72, True, close=True)
    else:
        for view, angle in (("front",0), ("quarter",.7)):
            render(scene, prefix+"_native_"+view, angle, False, native_size=True)
    new_geometry, new_poses = protected(scene)
    assert geometry == new_geometry
    assert poses.keys() == new_poses.keys()
    delta = max(float(np.max(np.abs(p-new_poses[rig][bone]))) for rig, bones in poses.items() for bone, p in bones.items())
    assert delta == 0
    scene["Jerusalem_R2_scope"] = "Material-only static review; solid outer cloth; quartered tabard; R4 deep dye; no installation"
    bpy.ops.wm.save_as_mainfile(filepath=str(output/(prefix+"_r2.blend")))
    rows.append({"kind":prefix, "source_sha256":sha(source), "pose_delta":delta, "mesh_coordinates_indices_exact":True,
                 "r4_recipe":recipe, "quartering":"Body, mounted shield/barding/pennon only", "outer_cloth":"solid, existing white Jerusalem shoulder print"})
assert all(sha(p)==input_hashes[p.name] for p in inputs)
(output/"receipt.json").write_text(json.dumps({"state":"PROPOSED", "inputs":input_hashes, "candidates":rows,
    "input_hashes_unchanged":True, "scope":"Static materials only, no motion/contact/installation acceptance"}, indent=2), encoding="utf-8")
