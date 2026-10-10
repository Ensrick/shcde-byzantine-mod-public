"""Reopen actual raw native replay, inspect equipped contacts and actor preservation."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/lord/animation_review/motion_safety_r16')]
import gear_kit as gk,compare_preservation as cp
from guard import matrix_values
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);root=Path('C:/CodexArtBackups/lord-varangian/shoulder_legs_r25/native_v1');fit=json.loads((root/'report.json').read_text());candidate=Path(bpy.data.filepath);assert cp.sha_file(candidate)==fit['candidate_sha256'];raw=np.load(root/'native_samples.npz')['review_positions'];s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Lord_R25_Native_Cape_Replay'];solid=cape.modifiers[0];rows=[];bodies=[];replay_error=0;names=fit['colliders'];protected=['Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_BG','Lord_Mace','Lord_R14_Lamellar_Torso','Lord_R17_Neck_and_Upper_Chest_Guard']
for i in range(121):
 s.frame_set(240+i);bpy.context.view_layer.update();solid.show_viewport=False;bpy.context.view_layer.update();v,t=gk.world_mesh(cape);replay_error=max(replay_error,float(np.linalg.norm(v-raw[i],axis=1).max()));solid.show_viewport=True;bpy.context.view_layer.update();v,t=gk.world_mesh(cape);tree=BVHTree.FromPolygons(v,t,all_triangles=True);contacts={}
 for n in names:
  q,f=gk.world_mesh(bpy.data.objects[n]);pairs=tree.overlap(BVHTree.FromPolygons(q,f,all_triangles=True));contacts[n]=len(pairs)
 bodies.append(dict(bones=cp.digest([(p.name,matrix_values(p.matrix),matrix_values(p.matrix_basis)) for p in rig.pose.bones]),surfaces={n:hashlib.sha256(gk.world_mesh(bpy.data.objects[n])[0].tobytes()).hexdigest() for n in protected}))
 rows.append(dict(frame=240+i,contacts=contacts))
 if i%30==0:print('## R25 actual native playback/contact audit',240+i,contacts,flush=True)
assert replay_error<1e-6
bpy.ops.wm.open_mainfile(filepath=fit['source']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for i,r in enumerate(bodies):
 bpy.context.scene.frame_set(240+i);bpy.context.view_layer.update();assert r['bones']==cp.digest([(p.name,matrix_values(p.matrix),matrix_values(p.matrix_basis)) for p in rig.pose.bones]);assert r['surfaces']=={n:hashlib.sha256(gk.world_mesh(bpy.data.objects[n])[0].tobytes()).hexdigest() for n in protected}
maxima={n:max(r['contacts'][n] for r in rows) for n in names};report=dict(status='PROPOSED; actual contact results, visual verdict pending',candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),source=fit['source'],source_sha256=fit['source_sha256'],samples=121,raw_replay_error_m=replay_error,actual_actor_bones_surfaces_exact=True,cape_maxima=maxima,rows=rows,movement_m=float(np.linalg.norm(raw-raw[0],axis=2).max()),maximum_step_m=float(np.linalg.norm(np.diff(raw,axis=0),axis=2).max()),wrap_gap_m=float(np.linalg.norm(raw[-1]-raw[0],axis=1).max()),limits='True raw cloth replay, no display filtering or loop closure. Triangle surface contact counts do not certify containment, self contact or invisible seam intent. Full visual review required.')
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R25 actual cloth result',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)
