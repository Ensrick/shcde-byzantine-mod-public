"""Reopen both sources; compare original full-action geometry and rig keys."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import bulk_surface,common as c
S=json.loads((H/'scene_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
code=(H.parent/'design_r71/verify.py').read_text(encoding='utf-8')
exec(compile(code[code.index('def digest('):code.index('def assets():')],str(H.parent/'design_r71/verify.py'),'exec'),globals())
allowed=['Mameluke_Arabic_Lance_R42','Mameluke_Sabre_Roll_Corrected_R10']
allowed_motion=list(dict.fromkeys(allowed+S.get('floor_fit',{}).get('objects',[])))
# Exact raw mesh/rest/constraint/action fingerprints cover unchanged source
# inputs. Native preservation samples match every encoded review phase, while
# the separate contact/floor/guard sweep checks all465 integer/half phases.
phases=list(range(1,234,2))
baseline=None;protected={};max_error=0.;proof=[]
for label,path in [('source',S['source']),('candidate',S['scene'])]:
 assert sha(path)==S['source_sha256' if label=='source' else 'sha256']
 bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
 # Compare every original raw asset except the explicitly corrected sleeve.
 owned_weapon_actions={o.animation_data.action.name for o in [bpy.data.objects[n] for n in allowed] if o.animation_data and o.animation_data.action}
 lance=bpy.data.objects[allowed[0]];current=np.array([v.co[:] for v in lance.data.vertices]);old=np.load(Path(S['scene']).parent/'ordinary_gear.npz')['lance_vertices']
 if label=='candidate':lance.data.vertices.foreach_set('co',old.astype(np.float32).ravel());lance.data.update()
 normalized_lance=mesh_fingerprint(lance)
 if label=='candidate':lance.data.vertices.foreach_set('co',current.astype(np.float32).ravel());lance.data.update()
 assets={'meshes':{o.name:mesh_fingerprint(o) for o in s.objects if o.type=='MESH' and o.name!=allowed[0]},
 'lance_non_coordinate_assets':normalized_lance,
 'curves':{o.name:digest({'dimensions':o.data.dimensions,'bevel':o.data.bevel_depth,'splines':[[sp.type,[list(p.co) for p in sp.points],[list(p.co) for p in sp.bezier_points]] for sp in o.data.splines]}) for o in s.objects if o.type=='CURVE'},
 'objects':{o.name:c.state(o) for o in s.objects if o.name not in allowed_motion and o.name!=S.get('floor_fit',{}).get('empty')},
 'rigs':{o.name:{b.name:[list(r) for r in b.matrix_local] for b in o.data.bones} for o in s.objects if o.type=='ARMATURE'},
 'materials':{m.name:c.material_hash(m) for m in bpy.data.materials},
 'actions':{a.name:digest(action_signature(a)) for a in bpy.data.actions if a.name not in owned_weapon_actions}}
 if baseline is None:baseline=assets
 else:
  for kind in ['meshes','curves','objects','rigs','lance_non_coordinate_assets']:assert assets[kind]==baseline[kind],('preservation',kind)
  for kind in ['materials','actions']:assert all(assets[kind].get(n)==v for n,v in baseline[kind].items()),('preservation',kind)
  q=np.array([v.co[:] for v in bpy.data.objects[allowed[0]].data.vertices]);old=np.load(Path(S['scene']).parent/'ordinary_gear.npz')['lance_vertices'];kit=np.load(Path(S['scene']).parent/'lance_kit_gear.npz')['lance_vertices']
  assert np.array_equal(q,kit) and np.flatnonzero(np.max(np.abs(q-old),axis=1)>1e-7).tolist()==S['changed_lance_vertices']
 visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render and o.name not in allowed_motion]
 rigs=[o for o in s.objects if o.type=='ARMATURE']
 for k,f in enumerate(phases):
  s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();state={}
  for o in visible:
   v,t=bulk_surface.surface(o);state[o.name]=hashlib.sha256(v.astype(np.float32).tobytes()+np.asarray(t,dtype=np.int32).tobytes()).hexdigest()
  for o in rigs:state['rig:'+o.name]=digest({b.name:[list(row) for row in b.matrix_basis] for b in o.pose.bones})
  if label=='source':protected[f]=state
  else:assert state==protected[f],('actual preserved surfaces/rig motion differ',f,[n for n in state if state[n]!=protected[f].get(n)])
  if k%64==0:print('## protected native lance death',label,f,flush=True)
(H/'preservation_checks.json').write_text(json.dumps({'scene_sha256':S['sha256'],'source_sha256':S['source_sha256'],
 'phases_per_scene':len(phases),'original_surface_count':len(visible),'raw_assets_materials_rest_keys_preserved':True,
 'declared_changes':S['allowed_changes'],'changed_sleeve_vertices':S['changed_lance_vertices'],
 'actual_body_horse_cloth_shield_blood_and_rig_motion_exact':True,'failed_samples':[],
 'limitations':'117 actual source/candidate native phases matching complete review bank, plus exact original raw assets/rest/object/action fingerprints. Separate contact/floor/guard sweep465 half phases. Only scoped loadout/ground-support assets excluded from motion equivalence; original raw saber/hip kit still compared. Not continuous collision or author/game acceptance.','installed':False},indent=2))
print('## complete preservation verified',len(phases),flush=True)
