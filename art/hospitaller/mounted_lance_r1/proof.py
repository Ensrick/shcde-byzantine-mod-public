"""Matched material baseline, native-size proofs and unobstructed static arms."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


source, foot, mounted, output = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:][:4]]
output.mkdir(parents=True, exist_ok=False)
inputs = [source] + [foot/("jerusalem_"+team+"_foot.blend") for team in ("blue", "red", "black")]
inputs += [mounted/"jerusalem_blue_mounted.blend"]
hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}


def setup(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "CUDA"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 96
    scene.render.resolution_x = scene.render.resolution_y = 640
    return scene


def render(scene, name, angle, target, scale):
    direction = Vector((math.sin(angle), -math.cos(angle), 1/math.sqrt(3))).normalized()
    camera = scene.camera
    camera.location = Vector(target)+direction*18
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = scale
    scene.render.filepath = str(output/(name+".png"))
    bpy.ops.render.render(write_still=True)


scene = setup(source)
scene.frame_set(241)
for view, angle in (("front", 0), ("quarter", .7)):
    render(scene, "before_"+view, angle, (0, -.25, 2.70), 6.2)
for team in ("blue", "red", "black"):
    scene = setup(foot/("jerusalem_"+team+"_foot.blend"))
    render(scene, team+"_side", math.pi/2, (0, -.25, 2.70), 6.2)
    scene.render.resolution_x = scene.render.resolution_y = 384
    # Existing on-foot carrier scale: prepare.py records 20.553074 pixels/scene unit.
    ppm = 20.55307408667557
    for view, angle in (("front", 0), ("quarter", .7)):
        render(scene, team+"_native_"+view, angle, (0, 0, 2.5), 384/ppm)
scene = setup(mounted/"jerusalem_blue_mounted.blend")
for name in ("Shield", "Hospitaller shoulder mantle | baked display", "Hospitaller back cape | baked display"):
    bpy.data.objects[name].hide_render = True
for view, angle in (("front", 0), ("left", math.pi/2), ("right", -math.pi/2), ("quarter", .7)):
    render(scene, "arms_"+view, angle, (0, -.2, 1.85), 2.4)
assert all(hashlib.sha256(p.read_bytes()).hexdigest() == hashes[p.name] for p in inputs)
(output/"receipt.json").write_text(json.dumps({"state": "PROPOSED", "inputs": hashes,
    "scope": "Matched original foot material, true-side colour views, six actual native-scale foot renders and four unobstructed mounted-arm diagnostics",
    "native_ppm": 20.55307408667557, "input_hashes_unchanged": True}, indent=2), encoding="utf-8")
