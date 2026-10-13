"""Full equipped combat stance and explicitly unoccluded arm diagnostic."""
import bpy,json,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_combat_idle_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt_a.json').read_text());C=O/b['candidate'];assert sha(C)==b['candidate_sha256'];folder=O/'proof_a';folder.mkdir(exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(600,4);sc.cycles.device='CPU';sc.render.resolution_x=600;sc.render.resolution_y=700;sc.render.use_motion_blur=False;rows=[];visibility={q.name:q.hide_render for q in bpy.data.objects if q.type=='MESH'}
for label,d,ortho,focus in [('front',(0,-1,.12),2.6,(0,0,.97)),('quarter',(-.7,-1,.12),2.6,(0,0,.97)),('side',(-1,0,.08),2.6,(0,0,.97)),('rear',(0,1,.12),2.6,(0,0,.97)),('elbow_unobstructed',(-1,0,.1),1.3,(0,-.18,1.15)),('grip_front',(0,-1,.15),.5,(-.30,-.37,1.11)),('grip_side',(-1,0,.08),.5,(-.30,-.37,1.11))]:
 hide=[]
 if label=='elbow_unobstructed':
  board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];hardware=json.loads((R/'art/varangian/review/left_arm_connection_r1/manifest_e.json').read_text())['new_hardware'];hide=[board.name]+[q.name for q in board.children_recursive if q.type=='MESH' and q.name not in hardware]+['Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']
 for n in hide:bpy.data.objects[n].hide_render=True
 cam=sc.camera;target=Vector(focus);cam.location=target+Vector(d).normalized()*3;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=ortho;p=folder/(label+'.png');comp.shot(p);rows.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frame':0,'source_sha256':b['candidate_sha256'],'hidden_render_only':hide})
 for n in hide:bpy.data.objects[n].hide_render=visibility[n]
assert all(q.hide_render==visibility[q.name] for q in bpy.data.objects if q.type=='MESH');assert sha(C)==b['candidate_sha256'];(O/'proof_receipt_a.json').write_text(json.dumps({'candidate_sha256':b['candidate_sha256'],'rows':rows,'saved_scene_unchanged':True},indent=2)+'\n');print('COMBAT_PROOF_COMPLETE',flush=True)
