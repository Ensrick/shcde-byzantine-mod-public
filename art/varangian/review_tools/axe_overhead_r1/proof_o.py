"""Equipped and unobstructed native DIAGNOSTIC B phases; no author-ready claim."""
import bpy,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';b=json.loads((O/'build_receipt_o.json').read_text());C=O/b['candidate'];sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert sha(C)==b['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(520,4);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.resolution_x=520;sc.render.resolution_y=620;turn=bpy.data.objects['Shared_Humanoid_Height'];cam=sc.camera;folder=O/'proof_o';folder.mkdir(exist_ok=False);records=[]
for view,angle,elev in [('front',0,8),('quarter',45,12),('side',90,8)]:
 for f in [0,26,34,40,64]:
  sc.frame_set(f);turn.rotation_euler.z=math.radians(angle);focus=Vector((0,-.05,1.1));el=math.radians(elev);cam.location=focus+Vector((0,-5*math.cos(el),5*math.sin(el)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.7;bpy.context.view_layer.update();p=folder/f'{view}_{f:02d}.png';comp.shot(p);records.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frame':f,'view':view,'kind':'Equipped diagnostic'})
for n in b['props']:
 if 'cloak' in n.lower() or n=='Varangian_Core_sword_shield_Shield':bpy.data.objects[n].hide_render=True
for ob in bpy.data.objects:
 if ob.parent and ob.parent.name=='Varangian_Core_sword_shield_Shield':ob.hide_render=True
for f in [26,34,40]:
 sc.frame_set(f);turn.rotation_euler.z=math.radians(90);focus=Vector((-.24,-.16,1.35));cam.location=focus+Vector((0,-5,0));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.4;bpy.context.view_layer.update();p=folder/f'elbow_{f:02d}.png';comp.shot(p);records.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frame':f,'view':'right chain','kind':'Unobstructed diagnostic; cloak/shield hidden for this render only'})
(O/'proof_receipt_o.json').write_text(json.dumps({'state':'NATIVE_PHASE_DIAGNOSTIC_PENDING_VISUAL_REVIEW','candidate_sha256':b['candidate_sha256'],'images':records,'source_saved':False},indent=2)+'\n');assert sha(C)==b['candidate_sha256'];print('B_DIAGNOSTIC_PHASES_READY',len(records),flush=True)
