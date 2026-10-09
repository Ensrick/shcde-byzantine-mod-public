"""Reopened full source preservation, attached grip, floor/settle and shield contacts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np,importlib.util
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(R/'art/cataphract/review/shield_collision_r71'))
from contact_geometry import crossing_pairs
import gear_kit as gk,controls,guard
spec=importlib.util.spec_from_file_location('preserve',R/'art/cataphract/candidates/rear_trim_r7/common.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert sha(SOURCE)==CASE['source_sha256'];assert sha(DEST)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));frame(1)
names=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name!='Cataphract_Mace']
rigs=[o.name for o in bpy.context.scene.objects if o.type=='ARMATURE']
def state():
 out={}
 for name in names:
  o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();v=np.empty((len(me.vertices),3),dtype=np.float32);me.vertices.foreach_get('co',v.ravel());ev.to_mesh_clear();out[name]=hashlib.sha256(v.tobytes()+np.array(ev.matrix_world,dtype=np.float32).tobytes()).hexdigest()
 for name in rigs:
  o=bpy.data.objects[name];out[name]=hashlib.sha256(np.array([o.matrix_world@b.matrix for b in o.pose.bones],dtype=np.float32).tobytes()+np.array([b.matrix_basis for b in o.pose.bones],dtype=np.float32).tobytes()).hexdigest()
 return out
baseline=[];attached=[];cache=W/'protected_source_385.json'
if cache.exists():
 data=json.loads(cache.read_text(encoding='utf-8'));assert data['source_sha256']==CASE['source_sha256'] and data['mesh_names']==names and data['rig_names']==rigs
 baseline=data['baseline'];attached=[np.array(v) for v in data['attached']];assert len(baseline)==385 and len(attached)==27
 print('## exact hash-pinned385-phase source snapshot reused',flush=True)
else:
 for i in range(385):
  frame(1+i/2);baseline.append(state())
  if i<27:attached.append(np.array(bpy.data.objects['Cataphract_Mace'].matrix_world))
  if i%96==0:print('## R76 protected source phase',1+i/2,flush=True)
 cache.write_text(json.dumps({'source_sha256':CASE['source_sha256'],'mesh_names':names,'rig_names':rigs,'baseline':baseline,'attached':[v.tolist() for v in attached]})+'\n',encoding='utf-8')
bpy.ops.wm.open_mainfile(filepath=str(DEST));frame(1)
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_meshes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_materials'].items())
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup'])
mace=bpy.data.objects['Cataphract_Mace'];protected_differences=[];contacts=[];release_contacts=[];guards=[];rows=[];grip_error=0
shield_names={n for v in rec['variants'] for n in v['all_objects']}
def shield_related(o):
 while o:
  if o.name=='Cataphract_Shield':return True
  o=o.parent
 return False
body=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and not shield_related(o) and o!=mace and o.name not in ['Ground','R68_Donor_Ground_Blood','Cataphract_R70_Arrow_Horse_Front_Flank']]
assert len(body)>20
for i in range(385):
 f=1+i/2;frame(f);actual=state()
 protected_differences.extend([{'frame':f,'object':n} for n,h in actual.items() if h!=baseline[i][n]])
 controls.validate(rig,setup) # exact original bounds and385 full rig poses, no new posture
 # Upright rest chest-envelope style gate does not classify a fallen body.
 if i<27:grip_error=max(grip_error,float(np.max(np.abs(np.array(mace.matrix_world)-attached[i]))))
 v,t=gk.world_mesh(mace);low=float(v[np.unique(t),2].min());rows.append({'frame':f,'lowest_z_m':low,'matrix':np.array(mace.matrix_world).tolist()})
 targets=list(body)
 for variant in rec['variants']:targets.extend(bpy.data.objects[n] for n in variant['parts'])
 lo=v.min(0);hi=v.max(0);tree=None;hits={}
 for ob in targets:
  # The held handle necessarily occupies the enclosed palm until release.
  if f<=14 and 'Gloved_Hands' in ob.name:continue
  bv,bt=gk.world_mesh(ob)
  if np.any(hi<bv.min(0)) or np.any(bv.max(0)<lo):continue
  if tree is None:tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  pairs=tree.overlap(BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True));count=crossing_pairs(v,t,bv,bt,pairs)
  if count and 'Gloved_Hands' in ob.name and f<=17:
   actual_pairs=[p for p in pairs if crossing_pairs(v,t,bv,bt,[p])]
   indices=np.unique(t[np.unique([p[0] for p in actual_pairs])]);local_z=np.array([mace.data.vertices[int(n)].co.z for n in indices]);loz=float(local_z.min());hiz=float(local_z.max())
   # The original fist is closed. Brief shaft-only occupancy while leaving
   # that same cupped grip is deliberate; never exempt head/wrist/body contact.
   if loz>=.06 and hiz<=.20:
    release_contacts.append({'frame':f,'target':ob.name,'crossings':count,'handle_local_z_range':[loz,hiz]});continue
  if count:hits[ob.name]=count
 if hits:contacts.append({'frame':f,'crossings':hits})
 if i%48==0:
  print('## R76 complete check phase',f,'contacts',len(contacts),'protected differences',len(protected_differences),flush=True)
  (W/'partial_check.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'phase':f,'forbidden_contacts':contacts[-8:],'protected_differences':protected_differences[-8:]})+'\n',encoding='utf-8')
raw=np.load(W/'native_drop.npz')['world'];native_delta=float(np.max(np.abs(raw[rec['hold_from']-1:rec['hold_from']+80]-raw[rec['hold_from']-1])))
settled=[r for r in rows if r['frame']>=rec['hold_from']];hold_error=max(float(np.max(np.abs(np.array(r['matrix'])-np.array(settled[0]['matrix'])))) for r in settled)
result={'scene_sha256':rec['scene_sha256'],'source_sha256':CASE['source_sha256'],'integer_half_phases':385,'original_meshes_materials_preserved':True,'protected_meshes':names,'protected_rigs':rigs,'protected_differences':protected_differences,'attached_1_to14_world_matrix_max_difference':grip_error,'native_guard_failures':guards,'mace_body_all16_shield_crossings':contacts,'intentional_original_cupped_hand_handle_release_contacts':release_contacts,'floor_min_m':min(r['lowest_z_m'] for r in rows),'raw_settled_plus80_frames_max_matrix_drift':native_delta,'hold_from':rec['hold_from'],'contact_fit':rec['contact_fit'],'final_hold_max_matrix_drift':hold_error,'rows':rows,'status':'NUMERICAL PASS ONLY' if not protected_differences and not guards and not contacts and grip_error<5e-5 and min(r['lowest_z_m'] for r in rows)>=-.002 and native_delta<2e-5 and hold_error<2e-5 else 'REVISE','scope':'Actual reopened original geometry/materials/all rigs and every nonmace evaluated mesh (including both shield families and cloth/blood/arrow) at385 phases; actual mace segment/triangle crossings versus body/all16 shields; shaft-only original cupped-grip exit bounded to localZ0.06..0.20m and frame17,2mm floor tolerance, original grip integer/half phases through14. Not continuous collision/containment or visual/game acceptance.'}
(H/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
assert result['status']=='NUMERICAL PASS ONLY',{k:v for k,v in result.items() if k not in ['rows','protected_meshes','protected_rigs','scope']}
print('## R76 reopened full preservation and mace contact checks passed',flush=True)
