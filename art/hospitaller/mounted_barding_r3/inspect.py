"""Inspect the real mounted horse/tack and render close source side views."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


source, out = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:][:2]]
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
scene.frame_set(scene.frame_current)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
rows = []
for obj in scene.objects:
    if obj.type != "MESH":
        continue
    ev = obj.evaluated_get(deps)
    coords = np.array([ev.matrix_world @ v.co for v in ev.data.vertices])
    rows.append({"object": obj.name, "vertices": len(coords), "bounds": [coords.min(0).tolist(), coords.max(0).tolist()],
                 "materials": [s.material.name if s.material else None for s in obj.material_slots],
                 "visible": not obj.hide_render, "parent": obj.parent.name if obj.parent else None,
                 "parent_bone": obj.parent_bone, "groups": [g.name for g in obj.vertex_groups]})
horse = bpy.data.objects["AnimalArmature"]
bones = {b.name: {"head": list(horse.matrix_world @ b.head), "tail": list(horse.matrix_world @ b.tail),
                   "matrix": [list(row) for row in horse.matrix_world @ b.matrix]} for b in horse.pose.bones}
(out/"inventory.json").write_text(json.dumps({"source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    "objects": rows, "horse_bones": bones}, indent=2), encoding="utf-8")
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "CUDA"
scene.cycles.device = "GPU"
scene.cycles.samples = 96
scene.render.resolution_x = 1000
scene.render.resolution_y = 760
scene.render.resolution_percentage = 100
for label, angle in (("left", math.pi/2), ("right", -math.pi/2), ("front", 0)):
    direction = Vector((math.sin(angle), -math.cos(angle), .22)).normalized()
    target = Vector((0, -.15, 1.65))
    scene.camera.location = target+direction*15
    scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = 3.2
    scene.render.filepath = str(out/("source_close_"+label+".png"))
    bpy.ops.render.render(write_still=True)
