"""Reopen R99; same-motion proof against R98, floor, fingers, corpse hold, contacts, preservation (as R97 against R95)."""
import bpy,json,sys,gc,math
from pathlib import Path
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks')]
import anim_cookbook as ac,compare_preservation as cp
m=json.loads((HERE/'manifest.json').read_text());assert cp.sha_file(bpy.data.filepath)==m['sha256']
r98=json.loads((AR/'death_melee_r98/manifest.json').read_text());assert r98['sha256']==m['source_sha256']
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
NEW=['Vanguard_R99_Death_javelin','Vanguard_R99_Death_spare_b','Vanguard_R99_Death_spare_c','Vanguard_R99_Death_sheathed']
KEPT=['Vanguard_R98_Death_shield','Vanguard_R98_Death_Scabbard','Vanguard_Death_Blood_R98']
for n in NEW+KEPT:
 o=bpy.data.objects[n];assert not o.hide_render and o.visible_get(),(n,'must be evaluated: visible in the view layer')
 assert n=='Vanguard_Death_Blood_R98' or o.rotation_mode=='QUATERNION',n
for n in ('Vanguard_R98_Death_sword','Vanguard_Sword','Vanguard_Javelin_Throw','Vanguard_Javelin_Left_A','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C','Vanguard_Sword_Sheathed'):
 assert bpy.data.objects[n].hide_render,n
# Same motion: R99 and R98 F-curves evaluated directly. Only the right arm may differ, and only before frame 12.
RIGHT={'clavicle_r','upperarm_r','lowerarm_r','hand_r'}
a99=ac.channelbag(bpy.data.actions[m['action']]);a98=ac.channelbag(bpy.data.actions[r98['action']])
c98={(f.data_path,f.array_index):f for f in a98.fcurves};assert len(c98)==len(a99.fcurves)
motion=dict(other_bones_max=0.,right_arm_from_12_max=0.,right_arm_before_12_max=0.)
times=[i*.25 for i in range(449)]
for f in a99.fcurves:
 g=c98[(f.data_path,f.array_index)];bone=f.data_path.split('"')[1] if '"' in f.data_path else ''
 for t in times:
  d=abs(f.evaluate(t)-g.evaluate(t))
  if bone in RIGHT and 'rotation_quaternion' in f.data_path:
   if t>=12:motion['right_arm_from_12_max']=max(motion['right_arm_from_12_max'],d)
   else:motion['right_arm_before_12_max']=max(motion['right_arm_before_12_max'],d)
  else:motion['other_bones_max']=max(motion['other_bones_max'],d)
assert motion['other_bones_max']<1e-6 and motion['right_arm_from_12_max']<1e-6,motion
inventory=json.loads((AR/'death_arrow_r95/source_inventory.json').read_text());assert inventory['sha256']==r98['source_sha256']
names=[n for n in inventory['objects'] if n in bpy.data.objects and not bpy.data.objects[n].hide_render and n!='Ground']+KEPT+NEW
def geometry(n):
 v,t=ac.world_mesh(bpy.data.objects[n]);assert len(v) and len(t),(n,'missing geometry');return v,t
body=set(next(iter(json.loads(Path(m['physics_source']).read_text())['actions'].values()))['rotation_quaternion'])
digits=[n for n in rig.pose.bones.keys() if n not in body and n!='root'];assert len(digits)>=40
minima={n:1e9 for n in names};max_finger_error=0;hold0=None;hold_error=0
samples=[i*.5 for i in range(165)]+[84,90,100,112]
for f in samples:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for n in names:
  v,t=geometry(n);minima[n]=min(minima[n],float(v[:,2].min()))
 for n in digits:
  p=rig.pose.bones[n];q=Quaternion(inventory['bones'][n]['q']);max_finger_error=max(max_finger_error,min((p.rotation_quaternion-q).magnitude,(p.rotation_quaternion+q).magnitude))
 for n,p in rig.pose.bones.items():assert max(abs(x-y) for x,y in zip(p.scale,inventory['bones'][n]['scale']))<1e-6
 if f>=82:
  state={n:[list(r) for r in rig.matrix_world@p.matrix] for n,p in rig.pose.bones.items()}
  state.update({n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in NEW+KEPT})
  if hold0 is None:hold0=state
  hold_error=max(hold_error,max(abs(x-y) for n in state for ra,rb in zip(state[n],hold0[n]) for x,y in zip(ra,rb)))
BODY=('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Male_Peasant_Legs','Male_Peasant_Feet','Male_Peasant_Arms')
PROPS=['Vanguard_R99_Death_javelin','Vanguard_R99_Death_spare_b','Vanguard_R99_Death_spare_c','Vanguard_R98_Death_shield']
REL=m['prop_release_frame'];contacts=[];early=[];sheathed=[]
for f in m['native_phase_source_frames']:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 trees={n:BVHTree.FromPolygons(*[x.tolist() for x in geometry(n)],all_triangles=True) for n in BODY+tuple(PROPS)+('Vanguard_R99_Death_sheathed',)}
 hits={}
 for i,a in enumerate(PROPS):
  for b in list(BODY)+PROPS[i+1:]:
   if a=='Vanguard_R98_Death_shield' and b in BODY:continue   # R98's approved strapped drop, checked in R98
   c=len(trees[a].overlap(trees[b]))
   if c:hits[a+'/'+b]=c
 sh={b:len(trees['Vanguard_R99_Death_sheathed'].overlap(trees[b])) for b in BODY}
 sheathed.append(dict(frame=f,hits={k:v for k,v in sh.items() if v}))
 if hits:(contacts if f>=REL+3 else early).append(dict(frame=f,hits=hits))
report=dict(sha256=m['sha256'],same_motion_vs_r98=motion,samples=len(samples),minimum_floor_m=minima,original_finger_max_error=max_finger_error,digit_bones_checked=len(digits),
 corpse_hold_max_matrix_error=hold_error,contact_hit_frames=contacts,early_contacts_before_release_plus_3=early,sheathed_sword_body_contacts=sheathed,
 scope='F-curve equality with R98 (all bones; right arm before frame 12 excepted), saved visible mesh floor at half frames, original finger locals/scales, corpse hold, native-phase surface intersections of the javelin, spares and shield with named body meshes and each other (shafts in the gripping fists to 3 frames after release excepted). Sheathed-sword contacts are reported, not gated. No continuous/self-collision/anatomical certificate.')
(HERE/'saved_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('## R99 motion',motion,'floor',min(minima.values()),'fingers',max_finger_error,'hold',hold_error,'contact frames',len(contacts),'early',len(early),flush=True)
assert max_finger_error<1e-6 and hold_error<3e-5
assert min(minima.values())>=-.001,sorted(minima.items(),key=lambda p:p[1])[:4]
assert not contacts,contacts[:6]
bad=[dict(frame=e['frame'],hits={k:v for k,v in e['hits'].items() if not k.endswith('/Male_Peasant_Arms')}) for e in early]
bad=[e for e in bad if e['hits']];assert not bad,bad[:6]
candidate,issues=cp.snapshot('Shared_Humanoid_CC0_Rig')
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=r98['source_scene']);assert cp.sha_file(r98['source_scene'])==r98['source_sha256']
source,issues2=cp.snapshot('Shared_Humanoid_CC0_Rig');differences=[]
for category in ('meshes','materials','images','object_hierarchy'):
 for n,v in source[category].items():
  if category=='images' and n=='Render Result':continue
  if cp.digest(v)!=cp.digest(candidate[category][n]):differences.append((category,n))
assert cp.digest(source['rig'])==cp.digest(candidate['rig'])
p=dict(sha256=m['sha256'],source_sha256=r98['source_sha256'],original_asset_differences=differences,original_native_rest_rig_equal=True,allowed_changes='R98 action and death copies plus javelin/spare/sheathed-sword death copies; originals hidden for this action.',limitations=issues+issues2)
(HERE/'preservation.json').write_text(json.dumps(p,indent=2)+'\n');assert not differences,differences
print('## R99 original geometry/materials/mounts/native rest rig preserved',flush=True)
