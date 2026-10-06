"""Quartered Jerusalem outfit on the unchanged approved on-foot ready pose."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import looks

args=sys.argv[sys.argv.index("--")+1:]
source,palette,output=[Path(p).resolve() for p in args[:3]]
output.mkdir(parents=True,exist_ok=False)
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(241)
rig=bpy.data.objects["Templar"]
pose={b.name:np.array(b.matrix) for b in rig.pose.bones}
geometry={o.name:(len(o.data.vertices),len(o.data.polygons)) for o in scene.objects if o.type=="MESH"}
emblem=looks.glyph("jerusalem")
native={r["index"]:tuple(r["rgb"]) for r in json.loads(palette.read_text())["colours"]}
cloth=[bpy.data.objects[n] for n in ("Body","Hospitaller shoulder mantle | baked display","Hospitaller back cape | baked display")]
original={o.name:o.data.materials[0] for o in cloth}
for obj in cloth:
    looks.textile_gate(obj)
    uv=obj.data.uv_layers.new(name="Jerusalem quarter UV")
    for loop in obj.data.loops:
        p=obj.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(.5+p.x/4,.5+(p.z-2.55)/4)
prefs=bpy.context.preferences.addons["cycles"].preferences;prefs.compute_device_type="CUDA";prefs.get_devices()
for device in prefs.devices:device.use=device.type=="CUDA"
scene.cycles.device="GPU";scene.cycles.samples=96;scene.render.resolution_x=scene.render.resolution_y=640
scene.view_settings.view_transform="Standard";scene.view_settings.look="None"
camera=scene.camera
for name,index in (("blue",2),("red",1),("black",6)):
    for obj in cloth:obj.data.materials[0]=looks.rider_material(original[obj.name],"jerusalem",native[index],emblem,obj.data.uv_layers[0].name)
    for label,angle in (("front",0),("quarter",.70),("rear",math.pi)):
        direction=Vector((math.sin(angle),-math.cos(angle),1/math.sqrt(3))).normalized();target=Vector((0,-.25,2.70))
        camera.location=target+direction*18;camera.rotation_euler=(-direction).to_track_quat("-Z","Y").to_euler();camera.data.ortho_scale=6.2
        scene.render.filepath=str(output/(name+"_"+label+".png"));bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output/("jerusalem_"+name+"_foot.blend")))
delta=max(float(np.max(np.abs(np.array(b.matrix)-pose[b.name]))) for b in rig.pose.bones)
assert delta==0
assert all((len(bpy.data.objects[n].data.vertices),len(bpy.data.objects[n].data.polygons))==counts for n,counts in geometry.items())
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
(output/"receipt.json").write_text(json.dumps({"state":"PROPOSED","source_sha256":source_hash,"pose_delta":delta,
    "geometry_counts_unchanged":True,"palette_sha256":hashlib.sha256(palette.read_bytes()).hexdigest(),
    "scope":"Three native colours, three views of ready frame241; no motion or installation approval",
    "emblem":"Own five-cross Jerusalem print, cloth-bound UV; opposite pigment across quartered white/team fabric"},indent=2))
