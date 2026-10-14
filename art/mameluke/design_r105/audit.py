"""Read-only full replay of the existing corrected attentive native, no rebuild."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r99'));import motion as a
sys.path.insert(0,str(H.parent/'design_r103'));import cuff_fit as f
S=json.loads((H.parent/'design_r103/scene_receipt.json').read_text(encoding='utf-8'))
C=json.loads((H.parent/'design_r103/source_motion_cache.json').read_text(encoding='utf-8'))
assert a.g.sha(S['scene'])==S['scene_sha256'];assert a.g.sha(C['cache'])==C['cache_sha256']
assert C['intake']['source_sha256']==S['source']['sha256']
with np.load(C['cache']) as bank:d={k:bank[k] for k in bank.files}
bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1);before=a.snapshot()
scene=bpy.context.scene;assert (scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==(1,145,40,1)
r=bpy.data.objects[a.ACTOR];profile=json.loads(r['cataphract_arm_guard_setup'])
fingers={b.name:np.array(b.matrix_basis) for b in r.pose.bones if any(t in b.name.lower() for t in ['thumb','index','middle','ring','pinky','finger'])};assert len(fingers)==40
delta=json.loads((H.parent/'design_r103/mesh_delta_final.json').read_text(encoding='utf-8'));scope={}
for n,part in delta['parts'].items():
 mesh=bpy.data.objects[n].data;ids=set(part['changed_vertex_ids']);scope[n]={p.index for p in mesh.polygons if any(i in ids for i in p.vertices)};assert scope[n]
 assert 'R105_RAW_FACE' not in mesh.attributes
 attr=mesh.attributes.new('R105_RAW_FACE','INT','FACE');attr.data.foreach_set('value',np.arange(len(mesh.polygons),dtype=np.int32));mesh.update()
assert a.g.digest({n:sorted(ids) for n,ids in scope.items()})==C['intake']['scope_sha256']
bpy.context.view_layer.update()
def contacts():
 q,u=f.mesh(bpy.data.objects[f.c.common.HAND]);tree=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);answer={}
 for n in scope:
  e=bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
  try:
   v=np.array([list(e.matrix_world@p.co) for p in m.vertices]);ids=np.empty(len(m.polygons),np.int32);m.attributes['R105_RAW_FACE'].data.foreach_get('value',ids);m.calc_loop_triangles()
   t=np.array([list(p.vertices) for p in m.loop_triangles if int(ids[p.polygon_index]) in scope[n]],np.int32);assert len(t)>20
   pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(tree)
   answer[n]={'triangles':len(t),'hand_triangles':len(u),'crossings':f.c.common.crossing_pairs(v,t,q,u,pairs)}
  finally:e.to_mesh_clear()
 return answer
rows=[];endpoint={};names=[a.ACTOR,a.HORSE,a.SWORD,a.SHIELD]
for i,phase in enumerate(d['phases']):
 a.frame(float(phase));a.controls.validate(r,profile)
 row={'frame':float(phase),'rider_pose_error':a.err(np.array([b.matrix for b in r.pose.bones]),d['pose_'+a.ACTOR][i]),'horse_pose_error':a.err(np.array([b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]),d['pose_'+a.HORSE][i]),'gear_world_error':max(a.err(bpy.data.objects[n].matrix_world,d['gear_'+n][i]) for n in [a.SWORD,a.SHIELD]),'original_hand_surface_error_m':a.err(a.surface(bpy.data.objects[f.c.common.HAND]),d['hand'][i]),'original_finger_basis_error':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in fingers.items())}
 assert max(v for k,v in row.items() if k!='frame')<2e-5,row
 if i%8==0:
  row['local_cuff_contacts']=contacts();expected=S['saved_reopened_checks'][i]['candidate_contact']
  for n,c in row['local_cuff_contacts'].items():assert c['crossings']==expected[n]['crossings'],('Existing attentive contact state changed',phase,n,c,expected[n])
 if i in [0,len(d['phases'])-1]:endpoint[i]={'world':{n:np.array(bpy.data.objects[n].matrix_world) for n in names},'basis':{n:np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones]) for n in names[:2]}}
 rows.append(row)
 if (phase-1)%48==0:print('## existing attentive replay',phase,flush=True)
for n in scope:
 mesh=bpy.data.objects[n].data;mesh.attributes.remove(mesh.attributes['R105_RAW_FACE']);mesh.update()
bpy.context.view_layer.update();counts=a.verify_protected(before)
seams={k:max(a.err(endpoint[0][k][n],endpoint[len(d['phases'])-1][k][n]) for n in endpoint[0][k]) for k in ['world','basis']};assert max(seams.values())<2e-5,seams
assert a.g.sha(S['scene'])==S['scene_sha256']
source_motion=json.loads((H.parent/'design_r99/idle_scene_receipt.json').read_text(encoding='utf-8'))['motion_source']
assert a.g.sha(source_motion['source'])==source_motion['sha256']
receipt={'scene':S['scene'],'scene_sha256':S['scene_sha256'],'operation':'Read-only review of the existing complete corrected R103 attentive saber idle. No new native, action copy, retarget, geometry, joint, finger, grip, shader or timing edits.','motion_source':source_motion,'source_action_approval':'../design_r78/AUTHOR_APPROVAL_2026-10-10.json','corrected_fit_approval':'../design_r103/AUTHOR_APPROVAL_2026-10-13.json','reference_cache':C['cache'],'reference_cache_sha256':C['cache_sha256'],'active_actions':{n:bpy.data.objects[n].animation_data.action.name for n in names},'frames':[1,145],'fps':40,'duration_seconds':3.6,'protected':counts,'fresh_replay_checks':rows,'loop_seams':seams,'coverage':'289 fresh native half phases compared against immutable R102 motion/gear/hand cache,37 fixed altered-cuff-face versus full hand samples compared with existing R103 saved evidence. Original lining170 contacts and underarm opening remain OPEN; no all-body or continuous clearance claim.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## complete attentive source preserved',S['scene_sha256'],flush=True)
