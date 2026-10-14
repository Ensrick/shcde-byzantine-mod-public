"""Reuse the complete compatible R98/R74 relaxed action on R103, no joint edits."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r99'));import motion as a
sys.path.insert(0,str(H.parent/'design_r103'));import cuff_fit as f
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r104');O.mkdir(parents=True,exist_ok=True)
S=json.loads((H.parent/'design_r103/scene_receipt.json').read_text(encoding='utf-8'))
D=json.loads((H.parent/'design_r98/idle_scene_receipt.json').read_text(encoding='utf-8'))
out=O/'Mameluke_R104_Lamellar_Relaxed_Saber.blend';assert not out.exists()
for rec in [S,D]:assert a.g.sha(rec['scene'])==rec['scene_sha256']
source_motion=D['motion_source'];assert a.g.sha(source_motion['source'])==source_motion['sha256']
original_cuff=json.loads((H.parent/'design_r102/scene_receipt.json').read_text(encoding='utf-8'));assert a.g.sha(original_cuff['scene'])==original_cuff['scene_sha256']
delta=json.loads((H.parent/'design_r103/mesh_delta_final.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=original_cuff['scene'])
unfitted={n:np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float32) for n in delta['parts']}
NAMES=[a.ACTOR,a.HORSE,a.SWORD,a.SHIELD];phases=np.arange(1,145.1,.5)
# Capture the actual complete compatible fitted action, not an old rig by name.
bpy.ops.wm.open_mainfile(filepath=D['scene']);a.frame(1)
source_snapshot=a.snapshot()
actions={n:bpy.data.objects[n].animation_data.action.name for n in NAMES};assert len(set(actions.values()))==4
source_structure={n:(bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,bpy.data.objects[n].parent_type,bpy.data.objects[n].parent_bone,np.array(bpy.data.objects[n].matrix_parent_inverse).tolist()) for n in NAMES}
rows=[]
for phase in phases:
 a.frame(float(phase));rows.append({'frame':float(phase),'world':{n:np.array(bpy.data.objects[n].matrix_world) for n in NAMES},'basis':{n:np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones]) for n in NAMES[:2]},'posed':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in NAMES[:2]},'horse':a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])})
 if (phase-1)%48==0:print('## complete compatible donor',phase,flush=True)
bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1);protected=a.snapshot()
for n in NAMES[:2]:
 assert source_snapshot['rest'][n]==protected['rest'][n],('rest mismatch',n)
 assert source_snapshot['constraints'][n]==protected['constraints'][n],('native controls mismatch',n)
for n in NAMES:
 ob=bpy.data.objects[n];state=(ob.parent.name if ob.parent else None,ob.parent_type,ob.parent_bone,np.array(ob.matrix_parent_inverse).tolist());assert state==source_structure[n],('attachment hierarchy differs',n)
finger_names=[b.name for b in bpy.data.objects[a.ACTOR].pose.bones if any(t in b.name.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(finger_names)==40
finger_bases={n:np.array(bpy.data.objects[a.ACTOR].pose.bones[n].matrix_basis) for n in finger_names}
profile=json.loads(bpy.data.objects[a.ACTOR]['cataphract_arm_guard_setup'])
with bpy.data.libraries.load(D['scene'],link=False) as (src,dst):dst.actions=list(actions.values())
for n,action in zip(NAMES,dst.actions):
 assert action is not None;action.name='Mameluke_R104_Relaxed_'+n;action.use_fake_user=True;bpy.data.objects[n].animation_data.action=action
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=145;scene.render.fps=40;scene.render.fps_base=1
scene['Mameluke_R104_scope']='Complete compatible R98 adoption of approved R74 relaxed saber idle, exact R103 outfit/hand/grip retained.'
scene['Mameluke_R104_author_review']='pending'
# Stable raw face selectors for the already approved local cuff changes.
scope={}
for n,part in delta['parts'].items():
 ids=set(part['changed_vertex_ids']);scope[n]={p.index for p in bpy.data.objects[n].data.polygons if any(i in ids for i in p.vertices)};assert scope[n]
def attributes(enable):
 for n in scope:
  mesh=bpy.data.objects[n].data
  if enable:
   att=mesh.attributes.new('R104_RAW_FACE','INT','FACE');att.data.foreach_set('value',np.arange(len(mesh.polygons),dtype=np.int32))
  else:mesh.attributes.remove(mesh.attributes['R104_RAW_FACE'])
  mesh.update()
 bpy.context.view_layer.update()
def contacts():
 q,u=f.mesh(bpy.data.objects[f.c.common.HAND]);hand=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);answer={}
 for n in scope:
  e=bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
  try:
   v=np.array([list(e.matrix_world@p.co) for p in m.vertices]);ids=np.empty(len(m.polygons),np.int32);m.attributes['R104_RAW_FACE'].data.foreach_get('value',ids);m.calc_loop_triangles()
   t=np.array([list(p.vertices) for p in m.loop_triangles if int(ids[p.polygon_index]) in scope[n]],np.int32);assert len(t)>20
   overlaps=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(hand)
   answer[n]={'triangles':len(t),'hand_triangles':len(u),'crossings':f.c.common.crossing_pairs(v,t,q,u,overlaps)}
  finally:e.to_mesh_clear()
 return answer
fitted={n:np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float32) for n in scope}
def coordinates(data):
 for n,points in data.items():bpy.data.objects[n].data.vertices.foreach_set('co',points.reshape(-1));bpy.data.objects[n].data.update()
 bpy.context.view_layer.update()
coordinates(unfitted);attributes(True);baseline_contacts={}
for i,expect in enumerate(rows):
 if i%8==0:
  a.frame(expect['frame']);baseline_contacts[expect['frame']]=contacts()
attributes(False);coordinates(fitted)
def audit(label):
 result=[];attributes(True)
 for i,expect in enumerate(rows):
  a.frame(expect['frame']);r=bpy.data.objects[a.ACTOR];a.controls.validate(r,profile)
  entry={'frame':expect['frame'],'whole_action_world_error':max(a.err(bpy.data.objects[n].matrix_world,m) for n,m in expect['world'].items()),'whole_action_basis_error':max(a.err(np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones]),m) for n,m in expect['basis'].items()),'whole_action_posed_error':max(a.err(np.array([b.matrix for b in bpy.data.objects[n].pose.bones]),m) for n,m in expect['posed'].items()),'horse_surface_error_m':a.err(a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']),expect['horse']),'original_finger_basis_error':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in finger_bases.items())}
  assert max(v for k,v in entry.items() if k!='frame')<2e-5,entry
  if i%8==0:
   entry['local_cuff_contacts']=contacts()
   entry['same_pose_original_cuff_contacts']=baseline_contacts[expect['frame']]
   for n,c in entry['local_cuff_contacts'].items():
    before=baseline_contacts[expect['frame']][n]
    c['change_from_original_same_pose']=c['crossings']-before['crossings']
    c['clearance_status']='clear_at_sample' if n==f.CUFF else 'OPEN inherited lining overlaps; counts may increase in relaxed pose'
    if n==f.CUFF:assert c['crossings']==0,('Metal cuff no longer clears hand',label,expect['frame'],c)
  result.append(entry)
  if (expect['frame']-1)%48==0:print('## exact complete adoption',label,expect['frame'],flush=True)
 attributes(False);return result
candidate=audit('candidate');a.frame(1);counts=a.verify_protected(protected)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));replay=audit('saved/reopened');a.verify_protected(protected)
assert all(a.g.sha(rec['scene'])==rec['scene_sha256'] for rec in [S,D])
seam=max(a.err(rows[0]['world'][n],rows[-1]['world'][n]) for n in NAMES);assert seam<2e-5
receipt={'scene':str(out),'scene_sha256':digest,'appearance_source':{'scene':S['scene'],'sha256':S['scene_sha256'],'author_approval':'../design_r103/AUTHOR_APPROVAL_2026-10-13.json'},'motion_source':{'scene':D['scene'],'sha256':D['scene_sha256'],'actions':actions,'underlying_approved_source':source_motion,'approval':'../design_r74/AUTHOR_APPROVAL_2026-10-09.json'},'operation':'Four complete compatible original actions copied; no key, geometry, material, joint, finger, grip or timing adjustment. Same native rest, constraints and parent frames required before transfer.','frames':[1,145],'fps':40,'duration_seconds':3.6,'protected':counts,'candidate_checks':candidate,'saved_reopened_checks':replay,'loop_world_seam_error':seam,'limits':'289 whole actor/horse/gear samples,37 fixed-cuff-face versus full hand observations repeated after save. Metal cuff must clear. Cloth lining clearance remains OPEN, including relaxed-pose count increase; numeric clearance/repair regression is NOT passed. No geometry changes to conceal it. Original underarm gap open; not continuous or all-body clearance. Inherited demonstration horse coat is not final palette.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## relaxed idle complete saved/reopened',digest,flush=True)
