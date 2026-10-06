"""Reopen R98; source-fall fidelity, floor, fingers, corpse hold, equipped contacts, preservation."""
import bpy,json,sys,gc,math
from pathlib import Path
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks')]
import anim_cookbook as ac,compare_preservation as cp
m=json.loads((HERE/'manifest.json').read_text());assert cp.sha_file(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
PROPS=['Vanguard_R98_Death_sword','Vanguard_R98_Death_shield'];KEPT=['Vanguard_R98_Death_Scabbard']
for n in PROPS+KEPT+['Vanguard_Death_Blood_R98']:
 o=bpy.data.objects[n];assert not o.hide_render and o.visible_get(),(n,'must render and be evaluated')
 assert n=='Vanguard_Death_Blood_R98' or o.rotation_mode=='QUATERNION',n
for n in ('Vanguard_Sword','Vanguard_Kite_Shield','Vanguard_Belt_Scabbard'):assert bpy.data.objects[n].hide_render,n
data=next(iter(json.loads(Path(m['physics_source']).read_text())['actions'].values()))
assert cp.sha_file(m['physics_source'])==m['physics_source_sha256']
body=set(data['rotation_quaternion']);arms={n for n in body if n.startswith(('clavicle','upperarm','lowerarm','hand'))}
KF=m['kneel']['KF'];legs={n for n in body if n.startswith(('pelvis','thigh','calf','foot','ball'))}
# Fidelity: every non-arm body bone follows the approved R4 source exactly (keys at the source's own frames).
def src0(n,t):
 i=min(int(t),len(data['frames'])-1);j=min(i+1,len(data['frames'])-1)
 return Quaternion(data['rotation_quaternion'][n][i]).slerp(Quaternion(data['rotation_quaternion'][n][j]),t-i)
# The approved R4 fall as retimed for the softer topple (manifest topple_retime: speed-capped table, eased blend).
RT=m['topple_retime'];TB=RT['table'];TE=TB[-1][0];BO=RT['blend_output_frames'];SE,SS=RT['blend_source']
def sm(a,b,x):w=max(0,min(1,(x-a)/(b-a)));return w*w*(3-2*w)
def src(n,t):
 if t<=KF:return src0(n,min(t,82))
 if t<=TB[0][0]:return src0(n,KF+(TB[0][1]-KF)*(t-KF)/(TB[0][0]-KF))
 if t<=TE:
  for (ta,sa),(tb,sb) in zip(TB,TB[1:]):
   if ta<=t<=tb:return src0(n,sa+(sb-sa)*(t-ta)/(tb-ta))
 if t<TE+BO:return src0(n,SE).slerp(src0(n,SS),sm(TE,TE+BO,t))
 return src0(n,min(82,SS+(82-SS)*min(1,(t-TE-BO)/(82-TE-BO))))
fidelity=0.;arm_after=0.
for t in [i*.25 for i in range(329)]:
 scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 for n in body:
  # Compare rotations, not raw components: keyed quaternions may be non-unit (Blender normalizes them when posing).
  q=rig.pose.bones[n].rotation_quaternion;assert q.magnitude>.5,(n,t,q.magnitude);s=src(n,t);d=math.degrees(q.normalized().rotation_difference(s.normalized()).angle);d=min(d,360-d)
  if n in arms:
   if t>=m['arm_blend_frames'][1]:arm_after=max(arm_after,d)
  elif n in legs and t<KF:continue   # rebuilt planted-feet kneel, checked below
  else:fidelity=max(fidelity,d)
# Kneel: hips never rise, toe joints stay planted, until both knees are down (frame KF).
KA=m['kneel']['knees_down_frame'];hz=[];balls={s:[] for s in 'lr'};toe_z=0.;boot_lift=0.
feet_obj=bpy.data.objects['Male_Peasant_Feet']
for t in [i*.25 for i in range(int(KF*4)+1)]:
 scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 hz.append((rig.matrix_world@rig.pose.bones['pelvis'].head).z)
 for s_ in 'lr':
  b=rig.matrix_world@rig.pose.bones['ball_'+s_].head
  if t<=KA:balls[s_].append(b)
  else:toe_z=max(toe_z,b.z)
 if t>KA:
  # Each boot keeps touching the ground while the foot rolls onto its top: lowest vertex per side of the body.
  v,_t=ac.world_mesh(feet_obj);mid=(rig.matrix_world@rig.pose.bones['pelvis'].head).x
  boot_lift=max(boot_lift,float(v[v[:,0]>mid][:,2].min()),float(v[v[:,0]<=mid][:,2].min()))
hip_rise=max(0.,max(b-a for a,b in zip(hz,hz[1:])))
ball_drift=max((p-v[0]).length for v in balls.values() for p in v)
kneel_check=dict(frames=[0,KF],knees_down_frame=KA,pelvis_start_z=hz[0],pelvis_kf_z=hz[-1],max_hip_rise_per_quarter_frame_m=hip_rise,max_toe_joint_drift_while_planted_m=ball_drift,max_toe_joint_height_while_untucking_m=toe_z,max_lowest_boot_height_while_untucking_m=boot_lift)
# Softer topple: the helmet's lowest point never drops faster than the limit and does not rebound after landing.
helm=bpy.data.objects['Vanguard_War_Helmet'];hl=[]
for t in [i*.25 for i in range(96,329)]:
 scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();hl.append(float(ac.world_mesh(helm)[0][:,2].min()))
speeds=[(a-b)/(.25/30) for a,b in zip(hl,hl[1:])];low_i=min(range(len(hl)),key=lambda i:hl[i])
head_check=dict(max_helmet_drop_speed_mps=max(speeds),helmet_lowest_m=hl[low_i],helmet_lowest_frame=24+low_i*.25,helmet_rebound_after_lowest_m=max(hl[low_i:])-hl[low_i],helmet_rest_m=hl[-1])
inventory=json.loads((AR/'death_arrow_r95/source_inventory.json').read_text());assert inventory['sha256']==m['source_sha256']
names=[n for n in inventory['objects'] if n in bpy.data.objects and not bpy.data.objects[n].hide_render and n!='Ground']+PROPS+KEPT
def geometry(n):
 v,t=ac.world_mesh(bpy.data.objects[n]);assert len(v) and len(t),(n,'missing geometry');return v,t
digits=[n for n in rig.pose.bones.keys() if n not in body and n!='root'];assert len(digits)>=40
minima={n:1e9 for n in names};max_finger_error=0;hold0=None;hold_error=0
for f in [i*.5 for i in range(165)]+[84,90,100,112]:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for n in names:
  v,t=geometry(n);minima[n]=min(minima[n],float(v[:,2].min()))
 for n in digits:
  p=rig.pose.bones[n];q=Quaternion(inventory['bones'][n]['q']);max_finger_error=max(max_finger_error,min((p.rotation_quaternion-q).magnitude,(p.rotation_quaternion+q).magnitude))
 for n,p in rig.pose.bones.items():assert max(abs(x-y) for x,y in zip(p.scale,inventory['bones'][n]['scale']))<1e-6
 if f>=82:
  state={n:[list(r) for r in rig.matrix_world@p.matrix] for n,p in rig.pose.bones.items()}
  state.update({n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in PROPS+KEPT})
  if hold0 is None:hold0=state
  hold_error=max(hold_error,max(abs(x-y) for n in state for ra,rb in zip(state[n],hold0[n]) for x,y in zip(ra,rb)))
BODY=('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Male_Peasant_Legs','Male_Peasant_Feet','Male_Peasant_Arms')
REL={'Vanguard_R98_Death_'+k:v for k,v in m['prop_release_frames'].items()}
contacts=[];scabbard=[]
for f in m['native_phase_source_frames']:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 trees={n:BVHTree.FromPolygons(*[x.tolist() for x in geometry(n)],all_triangles=True) for n in BODY+tuple(PROPS)+tuple(KEPT)}
 hits={}
 for i,a in enumerate(PROPS):
  for b in list(BODY)+PROPS[i+1:]:
   c=len(trees[a].overlap(trees[b]))
   # While held (to the controlled release) the sword grip is inside the fist and the shield is strapped to the forearm.
   if c and not (b=='Male_Peasant_Arms' and f<REL[a]+3):hits[a+'/'+b]=c
 if hits:contacts.append(dict(frame=f,hits=hits))
 scabbard.append(dict(frame=f,hits={b:len(trees[KEPT[0]].overlap(trees[b])) for b in BODY if trees[KEPT[0]].overlap(trees[b])}))
report=dict(sha256=m['sha256'],kneel=kneel_check,head=head_check,source_fall_max_deg_non_arm=fidelity,arm_max_deg_after_blend=arm_after,minimum_floor_m=minima,original_finger_max_error=max_finger_error,
 digit_bones_checked=len(digits),corpse_hold_max_matrix_error=hold_error,contact_hit_frames=contacts,scabbard_body_contacts=scabbard,
 scope='Kneel 0-20: hips never rise (per quarter frame), toe joints planted to the knees-down frame, then stay low while the feet roll onto their tops. Non-arm body bones equal the approved Hoplite R4 source at 329 quarter-frame samples (legs/pelvis from frame 20; arms after the 14-26 blend); saved visible mesh floor at half frames; original fingers/scales; corpse hold; native-phase surface intersections of sword and shield with named body meshes and each other (grip/forearm contact while held excepted). Scabbard contacts reported, not gated. No continuous/self-collision/anatomical certificate.')
(HERE/'saved_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('## R98 head',head_check,'kneel',kneel_check,'fidelity',fidelity,'arms after blend',arm_after,'floor',min(minima.values()),'fingers',max_finger_error,'hold',hold_error,'contact frames',len(contacts),flush=True)
assert fidelity<.05 and arm_after<.05,(fidelity,arm_after)  # degrees
assert hip_rise<.0025 and ball_drift<.005 and boot_lift<.04,kneel_check
assert head_check['max_helmet_drop_speed_mps']<1.6 and head_check['helmet_rebound_after_lowest_m']<.02,head_check
assert max_finger_error<1e-6 and hold_error<3e-5
assert min(minima.values())>=-.001,sorted(minima.items(),key=lambda p:p[1])[:4]
assert not contacts,contacts[:6]
candidate,issues=cp.snapshot('Shared_Humanoid_CC0_Rig')
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=m['source_scene']);assert cp.sha_file(m['source_scene'])==m['source_sha256']
source,issues2=cp.snapshot('Shared_Humanoid_CC0_Rig');differences=[]
for category in ('meshes','materials','images','object_hierarchy'):
 for n,v in source[category].items():
  if category=='images' and n=='Render Result':continue
  if cp.digest(v)!=cp.digest(candidate[category][n]):differences.append((category,n))
assert cp.digest(source['rig'])==cp.digest(candidate['rig'])
p=dict(sha256=m['sha256'],source_sha256=m['source_sha256'],original_asset_differences=differences,original_native_rest_rig_equal=True,allowed_changes='New action plus sword/shield/scabbard death copies and blood pool; originals hidden for this action.',limitations=issues+issues2)
(HERE/'preservation.json').write_text(json.dumps(p,indent=2)+'\n');assert not differences,differences
print('## R98 original geometry/materials/mounts/native rest rig preserved',flush=True)
