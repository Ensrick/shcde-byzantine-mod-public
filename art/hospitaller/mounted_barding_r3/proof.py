"""Matched source/candidate head views and native-density static proofs."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


folder,out = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:][:2]]
out.mkdir(parents=True,exist_ok=False)
inputs = {}
for style in ("jerusalem","templar"):
    source = folder/(style+"_head_neck_barding_r3.blend")
    inputs[source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    scene.frame_set(scene.frame_current)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type=="CUDA"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 96

    def render(name,angle,native=False):
        target = Vector((0,-.25,1.85) if native else (0,-.95,1.58))
        direction = Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(30 if native else 8)))).normalized()
        scene.camera.location = target+direction*16
        scene.camera.rotation_euler = (-direction).to_track_quat("-Z","Y").to_euler()
        scene.camera.data.ortho_scale = 300/57.37 if native else 1.42
        scene.render.resolution_x,scene.render.resolution_y = (300,300) if native else (1000,900)
        scene.render.resolution_percentage = 100
        scene.render.filepath = str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)

    for label,angle in (("quarter",.72),("opposite",-.72)):
        render(style+"_native_"+label,angle,True)
    if style=="jerusalem":
        for label,angle in (("left",math.pi/2),("right",-math.pi/2)):
            render("head_after_"+label,angle)
        for obj in scene.objects:
            if obj.name.startswith("Crusader R3 |"):
                obj.hide_render = True
        for number in range(2,7):
            bpy.data.objects["Naminoff_Gear_%02d"%number].hide_render = False
        for label,angle in (("left",math.pi/2),("right",-math.pi/2)):
            render("head_before_"+label,angle)
    assert hashlib.sha256(source.read_bytes()).hexdigest()==inputs[source.name]
(out/"proof_receipt.json").write_text(json.dumps({"state":"PROPOSED","inputs":inputs,
    "native_pixels_per_metre":57.37,"native_render_count":4,"matched_head_pairs":2,
    "source_files_unchanged":True,"scope":"Static reduced native proof only, not an atlas"},indent=2),encoding="utf-8")
