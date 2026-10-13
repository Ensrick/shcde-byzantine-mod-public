"""Every native frame in three fixed production views, only after inspected phases."""
import bpy,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();r=json.loads((O/'manifest_c.json').read_text());assert not r['failures'];C=O/r['candidate'];assert sha(C)==r['candidate_sha256'];g=json.loads((H/'PHASE_VISUAL_C.json').read_text());assert g['candidate_sha256']==sha(C) and g['state']=='PHASE_SELF_REVIEW_COMPLETE'
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(420,4)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;turn=bpy.data.objects['Shared_Humanoid_Height'];cam=sc.camera;sc.render.resolution_x=420;sc.render.resolution_y=480;records={};visibility={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'}
for name,facing,elev,ortho in [('game',2,30,2.8),('quarter',2,12,2.5),('side',1,10,2.5)]:
 folder=O/'frames_c'/name;folder.mkdir(parents=True,exist_ok=False)
 for f in range(90):
  sc.frame_set(f);turn.rotation_euler.z=math.radians((3-facing)*45);focus=Vector((0,0,.94));angle=math.radians(elev);cam.location=focus+Vector((0,-5*math.cos(angle),5*math.sin(angle)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=ortho;bpy.context.view_layer.update();assert all(o.hide_render==visibility[o.name] for o in bpy.data.objects if o.type=='MESH');comp.shot(folder/f'{f:03d}.png');print('ALERT_NATIVE_FRAME',name,f,flush=True)
 records[name]={'candidate_sha256':sha(C),'frames':{p.name:sha(p) for p in sorted(folder.glob('*.png'))},'facing':facing,'elevation':elev,'ortho_scale':ortho,'resolution':[420,480]};(O/'render_receipt_c.json').write_text(json.dumps(records,indent=2)+'\n')
assert sha(C)==r['candidate_sha256'];print('ALERT_ALL_NATIVE_COMPLETE',flush=True)
