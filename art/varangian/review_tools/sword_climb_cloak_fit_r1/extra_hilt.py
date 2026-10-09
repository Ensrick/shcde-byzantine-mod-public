"""Additional actual left-hip hilt view; preserve already-rendered angle evidence."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(600,8);sc=bpy.context.scene;device=review_device(sc);sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
bpy.data.objects['Ground'].hide_render=True;bpy.data.objects['Overnight ladder preview only'].hide_render=True
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians(-90)
records=[]
for f in (0,72):
 sc.frame_set(f);bpy.context.view_layer.update();gear=[bpy.data.objects[n] for n in ('Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension')]
 points=[o.matrix_world@Vector(c) for o in gear for c in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box]
 focus=Vector([(min(p[i] for p in points)+max(p[i] for p in points))/2 for i in range(3)])
 angle=math.radians(10);sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=1.4
 folder=OUT/'angles'/'sheath_hilt';folder.mkdir(parents=True,exist_ok=True);p=folder/f'{f:03}.png';assert not p.exists();comp.shot(p)
 records.append(dict(view='sheath_hilt',frame=f,file=str(p),sha256=sha(p),focus=list(focus),ortho_scale=1.4))
record('hilt_receipt.json',dict(candidate_sha256=r['candidate_sha256'],samples=records,render_device=device,author_review='pending'))
