"""Reversible neutral cloth and garment-only team-mask proof from frozen R1 scenes."""
import hashlib
import json
import math
import runpy
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
receipt, output = map(Path, args[:2])
key = args[2] if len(args) > 2 else "ready"
recipe = runpy.run_path(args[3]) if len(args) > 3 else None
manifest = json.loads(receipt.read_text())
clip = next(c for c in manifest["clips"] if c["key"] == key)
source = Path(clip["source"])
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source) == clip["sha256"]
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
scene.frame_set(int(clip["frames"][0]))
assert not [m for o in scene.objects if not o.hide_render for m in o.modifiers if m.type == "CLOTH" and m.show_render]
for obj in scene.objects:
    for modifier in obj.modifiers:
        if modifier.type == "COLLISION":
            modifier.show_render = modifier.show_viewport = False
    if obj.type == "LIGHT" or (obj.type == "MESH" and "ground" in obj.name.lower()):
        obj.hide_render = True

def pose_state():
    return {obj.name: {bone.name: [float(v) for row in bone.matrix for v in row]
                      for bone in obj.pose.bones}
            for obj in scene.objects if obj.type == "ARMATURE"}

original_pose = pose_state() if recipe else None
def pose_delta():
    current = pose_state()
    assert current.keys() == original_pose.keys() and current
    differences = []
    for name in current:
        assert current[name].keys() == original_pose[name].keys() and current[name]
        differences.extend(float(np.max(np.abs(np.array(current[name][bone])-original_pose[name][bone])))
                           for bone in current[name])
    return max(differences)

original_geometry = {obj.name: (len(obj.data.vertices), len(obj.data.polygons))
                     for obj in scene.objects if obj.type == "MESH" and not obj.hide_render} if recipe else None

# Scope comes from the frozen material/UV inventory, not sprite darkness.
cloth_names = {"Hospitaller Body trial texture", "Hospitaller tabard cloth cape", "Hospitaller tabard cloth mantle"}
target_image = next(i for i in bpy.data.images if i.name == "Templar_Hospitaller_trial.png")
w, h = target_image.size
pixels = np.empty(w * h * 4, dtype=np.float32)
target_image.pixels.foreach_get(pixels)
pixels = pixels.reshape(h, w, 4)
yy, xx = np.ogrid[:h, :w]
uv_region = (xx > 450 * w / 1600) & (xx < 1340 * w / 1600) & (yy > (h - 1580 * h / 1600)) & (yy < (h - 655 * h / 1600))
cloth_uv = uv_region & (pixels[:, :, :3].max(axis=2) < .22)
assert cloth_uv.sum() > w * h * .05
neutral = target_image.copy()
neutral.name = "Hospitaller neutral team cloth candidate (memory only)"
changed = pixels.copy()
tone = np.clip(.40 + pixels[:, :, :3].mean(axis=2) * .20, .40, .45)
changed[:, :, :3][cloth_uv] = np.repeat(tone[:, :, None], 3, axis=2)[cloth_uv]
if recipe:
    changed = recipe["neutral_pixels"](pixels, cloth_uv, bpy.data.images)
neutral.pixels.foreach_set(changed.ravel()); neutral.update()
if recipe: neutral.pack()
mask_image = bpy.data.images.new("Hospitaller cloth UV mask candidate", w, h, alpha=True)
mask_image.colorspace_settings.name = "Non-Color"
mask_pixels = np.zeros_like(pixels); mask_pixels[:, :, :3] = cloth_uv[:, :, None]; mask_pixels[:, :, 3] = 1
mask_image.pixels.foreach_set(mask_pixels.ravel()); mask_image.update()
mask_signals = {}
materials = {}
original_materials = {}
for obj in scene.objects:
    if obj.type != "MESH" or obj.hide_render:
        continue
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or mat.name in materials:
            continue
        materials[mat.name] = mat
        if mat.name not in cloth_names:
            continue
        if recipe: original_materials[mat.name] = mat.copy()
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        atlas = next(n for n in nodes if n.type == "TEX_IMAGE" and n.image == target_image)
        tex = nodes.new("ShaderNodeTexImage"); tex.image = mask_image; tex.interpolation = atlas.interpolation
        if atlas.inputs["Vector"].is_linked:
            links.new(atlas.inputs["Vector"].links[0].from_socket, tex.inputs["Vector"])
        atlas.image = neutral
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        signal = tex.outputs["Color"]
        colour_source = bsdf.inputs["Base Color"].links[0].from_node
        # Follow the actual nested cross overlays, retaining their anti-aliased boundaries.
        while colour_source.type == "MIX_RGB":
            invert = nodes.new("ShaderNodeMath"); invert.operation = "SUBTRACT"; invert.inputs[0].default_value = 1
            links.new(colour_source.inputs[0].links[0].from_socket, invert.inputs[1])
            multiply = nodes.new("ShaderNodeMath"); multiply.operation = "MULTIPLY"
            links.new(signal, multiply.inputs[0]); links.new(invert.outputs[0], multiply.inputs[1]); signal = multiply.outputs[0]
            if not colour_source.inputs[1].is_linked:
                break
            colour_source = colour_source.inputs[1].links[0].from_node
        if recipe:
            recipe["match_material"](mat, signal)
            if "team_signal" in recipe:
                signal = recipe["team_signal"](mat, signal)
        mask_signals[mat.name] = signal

roots = set()
for obj in scene.objects:
    if obj.type not in ("MESH", "ARMATURE") or obj.hide_render:
        continue
    while obj.parent:
        obj = obj.parent
    roots.add(obj)
root = bpy.data.objects.new("Read-only team proof common root", None); scene.collection.objects.link(root)
for obj in roots:
    world = obj.matrix_world.copy(); obj.parent = root; obj.matrix_world = world
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"; prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "CUDA"
assert any(d.use for d in prefs.devices)
scene.cycles.device = "GPU"; scene.cycles.use_denoising = False; scene.cycles.use_adaptive_sampling = False
scene.cycles.filter_width = .75; scene.cycles.seed = 0; scene.cycles.use_animated_seed = False
scene.render.use_persistent_data = True; scene.render.film_transparent = True
scene.render.use_compositing = False; scene.render.use_sequencer = False
scene.render.resolution_x = scene.render.resolution_y = 384; scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"; scene.view_settings.look = "None"
scene.view_settings.exposure = 0; scene.view_settings.gamma = 1; scene.view_settings.use_curve_mapping = False
target = Vector((0, 0, 2.5))
for role, offset, energy, size in [("key", (-4.6,-2.6,4.8),380,1.6),("fill",(-.4,-5,1.4),220,4)]:
    light = bpy.data.lights.new("Team proof " + role, "AREA"); light.shape = "DISK"; light.energy = energy * 6.25; light.size = size * 2.5
    obj = bpy.data.objects.new(light.name, light); scene.collection.objects.link(obj)
    obj.location = target + Vector(offset) * 2.5; obj.rotation_euler = (target-obj.location).to_track_quat("-Z","Y").to_euler()
world = bpy.data.worlds.new("Team proof world"); world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (.3,.3,.3,1); bg.inputs["Strength"].default_value = .4; scene.world = world
up = Vector((0,.5,math.sqrt(.75))); direction = Vector((0,math.sqrt(.75),-.5))
cam = bpy.data.objects.new("Team proof camera", bpy.data.cameras.new("Team proof camera")); scene.collection.objects.link(cam)
cam.data.type = "ORTHO"; cam.data.ortho_scale = 384 / manifest["ppm"]; cam.data.clip_end = 60
cam.location = -up * ((manifest["pivot"][1]-192)/manifest["ppm"]) - direction*30
cam.rotation_euler = direction.to_track_quat("-Z","Y").to_euler(); scene.camera = cam
folder = output / key; folder.mkdir(parents=True, exist_ok=False)
if recipe:
    # Store a material candidate, not a live simulation or a rewrite of the approved scene.
    mask_image.pack()
    root.rotation_euler.z = 0
    bpy.context.view_layer.update()
    assert pose_delta() < .00002, "Rig pose changed during a material-only correction"
    assert original_geometry == {obj.name: (len(obj.data.vertices), len(obj.data.polygons))
                                 for obj in scene.objects if obj.type == "MESH" and not obj.hide_render}
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "material-candidate.blend"))
for facing in range(8):
    root.rotation_euler.z = math.radians((3-facing)*45); bpy.context.view_layer.update()
    scene.cycles.samples = 64; scene.render.filepath = str(folder / f"neutral-f{facing}.png")
    bpy.ops.render.render(write_still=True)
if recipe:
    scene.render.resolution_x = scene.render.resolution_y = 768
    native_scale = cam.data.ortho_scale; cam.data.ortho_scale = 7.5
    slots = [(slot, slot.material) for obj in scene.objects if obj.type == "MESH" and not obj.hide_render
             for slot in obj.material_slots if slot.material and slot.material.name in cloth_names]
    for stage in ("before", "neutral"):
        for slot, mat in slots:
            slot.material = original_materials[mat.name] if stage == "before" else mat
        for facing in (0, 3, 4):
            root.rotation_euler.z = math.radians((3-facing)*45)
            bpy.context.view_layer.update()
            scene.render.filepath = str(folder / f"close-{stage}-f{facing}.png")
            bpy.ops.render.render(write_still=True)
    cam.data.ortho_scale = native_scale
    scene.render.resolution_x = scene.render.resolution_y = 384
saved = []
if recipe and recipe.get("MASK_WORLD_BLACK", False):
    bg.inputs["Color"].default_value = (0, 0, 0, 1)
    scene.render.dither_intensity = 0
for mat in materials.values():
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    old = out.inputs["Surface"].links[0].from_socket; saved.append((mat, out, old))
    emit = nodes.new("ShaderNodeEmission"); emit.inputs["Color"].default_value = (0,0,0,1)
    if mat.name in mask_signals:
        links.new(mask_signals[mat.name], emit.inputs["Color"])
    links.new(emit.outputs[0], out.inputs["Surface"])
for facing in range(8):
    root.rotation_euler.z = math.radians((3-facing)*45); bpy.context.view_layer.update()
    scene.cycles.samples = 32; scene.render.filepath = str(folder / f"mask-f{facing}.png")
    bpy.ops.render.render(write_still=True)
if recipe:
    scene.render.resolution_x = scene.render.resolution_y = 768
    cam.data.ortho_scale = 7.5
    for facing in (0, 3, 4):
        root.rotation_euler.z = math.radians((3-facing)*45); bpy.context.view_layer.update()
        scene.render.filepath = str(folder / f"close-mask-f{facing}.png")
        bpy.ops.render.render(write_still=True)
assert sha(source) == clip["sha256"], "Frozen source changed"
if recipe:
    root.rotation_euler.z = 0; bpy.context.view_layer.update()
    pose_error = pose_delta()
    assert pose_error < .00002, "Material preview changed the rig pose"
(folder / "receipt.json").write_text(json.dumps({"sourceSha256": clip["sha256"], "scriptSha256": sha(__file__),
    "frame": clip["frames"][0], "frozenSourceUnchanged": True, "maskMaterials": sorted(mask_signals),
    "neutralClothSRGB": recipe["REPORT"]["changedClothQuantiles"] if recipe else [.40,.45],
    "materialRecipe": recipe["REPORT"] if recipe else None,
    "materialRecipeSha256": sha(args[3]) if recipe else None,
    "poseMaxMatrixDelta": pose_error if recipe else None,
    "poseWithinTolerance": pose_error < .00002 if recipe else None,
    "geometryCountsExact": bool(recipe and original_geometry),
    "frameCoverage": "Starting ready pose; eight native facings; three close matched before/after views" if recipe else "Starting ready pose; eight native facings",
    "poseChanged": False, "physicsLive": False, "installed": False}, indent=2))
print("PROPOSED eight-facing neutral cloth and cross-protected masks; source unchanged.", flush=True)
