"""Reopen candidate; preservation, actual floor surfaces and equipped contacts."""
import bpy,json,sys,gc,math,hashlib
from pathlib import Path
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks')]
import anim_cookbook as ac,compare_preservation as cp
m=json.loads((HERE/'manifest.json').read_text());assert cp.sha_file(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
for name in ('Vanguard_R95_Death_shield','Vanguard_R95_Death_sword','Vanguard_R95_Death_Scabbard'):
 assert bpy.data.objects[name].rotation_mode=='QUATERNION',('Baked prop rotation channels must match rotation mode',name)
inventory=json.loads((HERE/'source_inventory.json').read_text());original=set(inventory['objects'])
names=[n for n in original if n in bpy.data.objects and not bpy.data.objects[n].hide_render and n!='Ground']
names+=['Vanguard_R95_Death_shield','Vanguard_R95_Death_sword','Vanguard_R95_Death_Scabbard','Vanguard_R95_Chest_Arrow']
def geometry(n):
 v,t=ac.world_mesh(bpy.data.objects[n]);assert len(v) and len(t),(n,'missing geometry');return v,t
minima={n:1e9 for n in names};rows=[];prev=None;max_joint_step=0;max_finger_error=0;hold0=None;hold_error=0
body=set(json.loads(Path(m['physics_source']).read_text())['actions'].values().__iter__().__next__()['rotation_quaternion'])
digits=[n for n in rig.pose.bones.keys() if n not in body and n!='root'];assert len(digits)>=40
samples=[i*.5 for i in range(165)]+[84,90,100,112]
for f in samples:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for n in names:
  v,t=geometry(n);minima[n]=min(minima[n],float(v[:,2].min()))
 for n in digits:
  p=rig.pose.bones[n];q=Quaternion(inventory['bones'][n]['q']);err=min((p.rotation_quaternion-q).magnitude,(p.rotation_quaternion+q).magnitude);max_finger_error=max(max_finger_error,err)
 for n,p in rig.pose.bones.items():assert max(abs(x-y) for x,y in zip(p.scale,inventory['bones'][n]['scale']))<1e-6
 world={n:(rig.matrix_world@p.matrix).to_quaternion() for n,p in rig.pose.bones.items()}
 if prev and f<=82:
  max_joint_step=max(max_joint_step,max(min(math.degrees(q.rotation_difference(prev[n]).angle),360-math.degrees(q.rotation_difference(prev[n]).angle)) for n,q in world.items()))
 prev=world
 if f>=82:
  state={n:[list(r) for r in rig.matrix_world@p.matrix] for n,p in rig.pose.bones.items()}
  state.update({n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in ('Vanguard_R95_Death_shield','Vanguard_R95_Death_sword','Vanguard_R95_Chest_Arrow')})
  if hold0 is None:hold0=state
  hold_error=max(hold_error,max(abs(x-y) for n in state for ra,rb in zip(state[n],hold0[n]) for x,y in zip(ra,rb)))
 rows.append(dict(frame=f,head=list(rig.matrix_world@rig.pose.bones['Head'].head),knees={s:list(rig.matrix_world@rig.pose.bones['calf_'+s].head) for s in 'lr'},elbows={s:list(rig.matrix_world@rig.pose.bones['lowerarm_'+s].head) for s in 'lr'}))
contacts=[]
for f in m['native_phase_source_frames']:
 if f<14:continue
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 targets={n:BVHTree.FromPolygons(*[x.tolist() for x in geometry(n)],all_triangles=True) for n in ('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Male_Peasant_Legs','Male_Peasant_Feet','Male_Peasant_Arms')}
 hits={}
 for prop in ('Vanguard_R95_Death_shield','Vanguard_R95_Death_sword'):
  v,t=geometry(prop);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  for n,target in targets.items():
   count=len(tree.overlap(target))
   if count:hits[prop+'/'+n]=count
 if hits:contacts.append(dict(frame=f,hits=hits))
report=dict(sha256=m['sha256'],samples=len(samples),sample_step_frames=.5,minimum_floor_m=minima,original_finger_max_error=max_finger_error,digit_bones_checked=len(digits),corpse_hold_max_matrix_error=hold_error,maximum_half_frame_joint_step_deg=max_joint_step,contact_hit_frames=contacts,rows=rows,
 scope='Saved actual current visible mesh floor at half frames, original finger locals and scales, corpse hold, and native-phase released equipment surface intersections against named armor/head/limb meshes. No continuous/self-collision/anatomical certificate.')
(HERE/'saved_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('## R95 floor',min(minima.values()),'fingers',max_finger_error,'hold',hold_error,'contact frames',len(contacts),flush=True)
assert max_finger_error<1e-6 and hold_error<3e-5
assert min(minima.values())>=-.001,sorted(minima.items(),key=lambda p:p[1])[:4]
assert not contacts,contacts[:5]
# Independent immutable-asset comparison; new death props/arrow/blood are allowed.
candidate,issues=cp.snapshot('Shared_Humanoid_CC0_Rig')
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=m['source_scene']);assert cp.sha_file(m['source_scene'])==m['source_sha256']
source,issues2=cp.snapshot('Shared_Humanoid_CC0_Rig');differences=[]
for category in ('meshes','materials','images','object_hierarchy'):
 for n,v in source[category].items():
  if category=='images' and n=='Render Result':continue
  if cp.digest(v)!=cp.digest(candidate[category][n]):differences.append((category,n))
assert cp.digest(source['rig'])==cp.digest(candidate['rig'])
p=dict(sha256=m['sha256'],source_sha256=m['source_sha256'],original_asset_differences=differences,original_native_rest_rig_equal=True,allowed_changes='New action plus death-prop copies, smaller chest arrow and blood pool. Original sword/shield hidden for this action; immutable data and original mounting retained.',limitations=issues+issues2)
(HERE/'preservation.json').write_text(json.dumps(p,indent=2)+'\n');assert not differences,differences
print('## R95 original geometry/materials/mounts/native rest rig preserved',flush=True)
