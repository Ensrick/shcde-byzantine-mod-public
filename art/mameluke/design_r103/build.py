"""Save the local lamellar cuff candidate and verify original native data/motion."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
a=f.c.a
out=f.O/'Mameluke_R103_Lamellar_Cuff_Fit.blend';assert not out.exists()
f.open_source();protected=a.snapshot();ob=bpy.data.objects[f.CUFF];structure=f.c.structure(ob)
before=[]
for phase in np.arange(1,145.1,.5):
 a.frame(float(phase));before.append({'frame':float(phase),'poses':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [a.ACTOR,a.HORSE]},'gear':{n:np.array(bpy.data.objects[n].matrix_world) for n in [a.SWORD,a.SHIELD]},'hand':a.surface(bpy.data.objects[f.c.common.HAND]),'contact':f.contacts()})
 if (phase-1)%24==0:print('## source baseline',phase,flush=True)
a.frame(1);delta=f.apply(.004,.010);assert f.c.structure(ob)==structure
(H/'mesh_delta.json').write_text(json.dumps(delta,indent=2),encoding='utf-8')
protected['meshes'][f.CUFF]=a.g.geo(ob);counts=a.verify_protected(protected)

def check(label):
 rows=[]
 for expected in before:
  a.frame(expected['frame']);p=max(a.err(v,np.array([b.matrix for b in bpy.data.objects[n].pose.bones])) for n,v in expected['poses'].items());g=max(a.err(v,bpy.data.objects[n].matrix_world) for n,v in expected['gear'].items());h=a.err(expected['hand'],a.surface(bpy.data.objects[f.c.common.HAND]));assert max(p,g,h)<2e-5
  contact=f.contacts();assert contact['crossings']<=expected['contact']['crossings'],('New cuff/hand contact regression',label,expected['contact'],contact)
  rows.append({'frame':expected['frame'],'pose_error':p,'gear_error':g,'original_hand_surface_error_m':h,'source_contact':expected['contact'],'candidate_contact':contact})
  if (expected['frame']-1)%24==0:print('## cuff native check',label,expected['frame'],flush=True)
 assert f.c.structure(bpy.data.objects[f.CUFF])==structure
 a.verify_protected(protected);return rows

candidate=check('candidate');a.frame(1);out.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));reopened=check('saved/reopened');assert a.g.sha(f.S['scene'])==f.S['scene_sha256']
receipt={'scene':str(out),'scene_sha256':digest,'source':{'scene':f.S['scene'],'sha256':f.S['scene_sha256']},'operation':delta['operation'],'changed_vertices':len(delta['changed_vertex_ids']),'unchanged_same_mesh_vertices':delta['unchanged_vertices'],'topology_UV_weights_unchanged':True,'hand_raw_geometry_visibility_fingers_pose_unchanged':True,'protected_data':counts,'source_vs_candidate_checks':candidate,'saved_reopened_checks':reopened,'coverage':'Current original complete 3.6s attentive saber idle,289 half-frame phases plus289 saved/reopened checks. Broad actual wrist contacts must not increase; inherited surface intersections remain and do not certify complete clothing contact. Other actions/styles/variants deferred.','author_review':'pending','registry_promoted':False,'installed':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## saved and reopened local cuff',digest,flush=True)
