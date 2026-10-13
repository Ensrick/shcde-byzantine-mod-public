"""Matched full-chain equipped phases and separately labelled diagnostic views."""
import bpy,json,hashlib,importlib.util,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_natural_guard_r4'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();r=json.loads((O/'build_receipt_c.json').read_text());C=O/r['candidate'];assert sha(C)==r['candidate_sha256'];folder=O/'proof_e';folder.mkdir(exist_ok=False);rows=[]
freeze=json.loads((H/'FAILED_PROOF_C_INTERRUPTION.json').read_text());assert freeze['candidate_sha256']==sha(C)
for name,digest in freeze['files'].items():
 q=R/name
 if q.suffix=='.png':
  assert sha(q)==digest;(folder/q.name).write_bytes(q.read_bytes())
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
for label,path,frames in [('baseline',R/'art/varangian/review/sword_alert_arm_guard_r3/candidate_b.blend',[0]),('alert',C,[0,22,45,68])]:
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;comp.setup_camera(600,4);sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.resolution_x=600;sc.render.resolution_y=700;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;visibility={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'}
 for f in frames:
  sc.frame_set(f);turn.rotation_euler.z=0;bpy.context.view_layer.update()
  for name,d in [('front',(0,-1,.12)),('quarter',(-.7,-1,.12)),('side',(-1,0,.08)),('rear',(0,1,.12))]:
   if label=='baseline' and name=='rear':continue
   if f!=0 and name in ['front','side']:continue
   cam=sc.camera;focus=Vector((0,0,1.05));cam.location=focus+Vector(d).normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.6;p=folder/f'{label}_{name}_{f:03d}.png';
   if not p.exists():comp.shot(p)
   rows.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frame':f,'source_sha256':sha(path),'visibility':'full equipped'})
  if label=='alert' and f==0:
   rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];focus=Vector((0,-.12,1.22));cam=sc.camera
   for name,d in [('inner_shield_arm',(.65,-1,.3)),('arms_unobstructed',(0,-1,.12)),('arms_true_side',(-1,0,.1))]:
    board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];hardware=json.loads((R/'art/varangian/review/left_arm_connection_r1/manifest_e.json').read_text())['new_hardware'];decor=[o.name for o in board.children_recursive if o.type=='MESH' and o.name not in hardware]
    hide=[] if name=='inner_shield_arm' else [board.name]+decor+['Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']
    if name=='inner_shield_arm':
     normal=board.matrix_world.to_3x3().col[1].normalized();side=board.matrix_world.to_3x3().col[0].normalized();up=board.matrix_world.to_3x3().col[2].normalized();d=-normal+.45*side+.2*up
    # Hardware stays visible. Only documented render-only occluders are hidden.
    for n in hide:bpy.data.objects[n].hide_render=True
    cam.location=focus+Vector(d).normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.3;p=folder/f'diagnostic_{name}.png'
    if not p.exists():comp.shot(p)
    rows.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frame':0,'source_sha256':sha(path),'visibility':'render-only hidden '+', '.join(hide)})
    for n in hide:bpy.data.objects[n].hide_render=visibility[n]
   assert all(o.hide_render==visibility[o.name] for o in bpy.data.objects if o.type=='MESH')
(O/'proof_receipt_e.json').write_text(json.dumps({'candidate_sha256':sha(C),'rows':rows,'saved_scene_unchanged':True},indent=2)+'\n');print('ALERT_PROOF_COMPLETE',flush=True)
