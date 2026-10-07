"""Bake the fitted one-handed walk into a copy of one approved rest scene (sword or axe).
Native guarded leg controls are installed on the copy; weapon, shield and clasp follow their approved mounts."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
H=Path(__file__).absolute().parent;args=sys.argv[sys.argv.index('--')+1:];REV=Path(args[0]);KEY=args[1];VAR=REV.parent;ART=VAR.parent;REPO=ART.parent
sys.path[:0]=[str(ART/'tools'),str(REV/'danish_straight_legs_r5')];import anim_cookbook as ac,controls
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();mat=lambda m:[list(r) for r in m]
cal=json.loads((H/'calibration.json').read_text());S=cal['scenes'][KEY];fit=json.loads((H/'fitted.json').read_text())
source=REPO/S['path'];assert sha(source)==S['sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
WEAPON=bpy.data.objects[S['weapon']];SHIELD=bpy.data.objects['Varangian_Core_sword_shield_Shield'];CLASPS=[bpy.data.objects[n] for n in S['clasps_in_chest']]
CAPES=['Broad shoulder drape and clasp fronts','Varangian back mantle | Corrective bake']
# Snapshot the approved frame-1 cloak midsurface (world) and the chest frame, for the separate cloth bake.
sc.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();cloak={}
for n in CAPES:
 o=bpy.data.objects[n];saved=[(m,m.show_viewport,m.show_render) for m in o.modifiers]
 for m,_,_ in saved:m.show_viewport=False;m.show_render=False
 bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());cloak[n]=[list(ev.matrix_world@v.co) for v in ev.data.vertices]
 for m,v,r in saved:m.show_viewport=v;m.show_render=r
chest_rest=mat(rig.matrix_world@rig.pose.bones['spine_03'].matrix)
# Install the same native guarded legs as the calibration (deterministic), then bake.
for stem in ('thigh','calf','foot'):
 for side in ('r','l'):
  p=rig.pose.bones[stem+'_'+side];p.rotation_quaternion=(1,0,0,0);p.location=(0,0,0)
rig.animation_data_clear();bpy.context.view_layer.update()
neutral={s:rig.data.bones['foot_'+s].matrix_local.to_3x3() for s in ('r','l')};setups={'leg_'+s:controls.install(rig,'leg',s,neutral[s]) for s in ('r','l')}
for k,s in setups.items():
 c=cal['native'][k]['setup'];a=json.loads(json.dumps(s['limits_deg']));assert s['controls']==c['controls'] and abs(s['rest_flex_deg']-c['rest_flex_deg'])<1e-9,k
 assert all(abs(x-y)<1e-9 for r in a for u,v in zip(a[r],c['limits_deg'][r]) for x,y in zip(u,v)),k
 controls.validate(rig,s)
LEGS={n+'_'+s for n in ('thigh','calf','foot') for s in 'lr'}
keys={};previous={};states=[]
def put(dst,path,val,t):
 for i,v in enumerate(val):dst.setdefault((path,i),[]).extend([float(t),float(v)])
for row in fit['rows']:
 t=row['frame']
 for n,p in row['body'].items():
  if n in LEGS:continue
  b=rig.pose.bones[n];b.rotation_quaternion=Quaternion(p['q']);b.location=p['loc']
 for k,v in row['controls'].items():controls.set_pose(rig,setups[k],v['proximal'],v['flex'],0,v['end'])
 bpy.context.view_layer.update()
 for n,p in row['body'].items():
  if n in LEGS:continue
  q=Quaternion(p['q']);q.make_compatible(previous.get(n,q));previous[n]=q.copy();put(keys,f'pose.bones["{n}"].rotation_quaternion',q,t);put(keys,f'pose.bones["{n}"].location',p['loc'],t)
 for k,s in setups.items():
  for role in ('Proximal','Hinge','End'):put(keys,f'pose.bones["{s["controls"][role]}"].rotation_euler',rig.pose.bones[s['controls'][role]].rotation_euler,t)
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
 states.append(dict(frame=t,weapon=hand@Matrix(S['weapon_in_hand']),shield=fore@Matrix(S['shield_in_forearm']),clasps={c.name:chest@Matrix(S['clasps_in_chest'][c.name]) for c in CLASPS}))
 if t%15==0:print('ONEHAND_WALK_BAKE',KEY,t,flush=True)
action=ac.write_keys('Varangian_OneHand_Walk_R2',rig,keys);action.use_fake_user=True;ac.play(rig,action)
# Props: keyed rigid followers of their approved mounts, parented to the facing turntable like the Danish walk/death.
prop_actions={}
for obj,getter in [(WEAPON,lambda st:st['weapon']),(SHIELD,lambda st:st['shield'])]+[(c,(lambda name:lambda st:st['clasps'][name])(c.name)) for c in CLASPS]:
 obj.animation_data_clear();obj.parent=turn;obj.parent_type='OBJECT';obj.parent_bone='';obj.matrix_parent_inverse=Matrix.Identity(4);obj.rotation_mode='QUATERNION';dst={};prev=None
 for st in states:
  m=turn.matrix_world.inverted()@getter(st);l,q,s=m.decompose();q.make_compatible(prev or q);prev=q.copy();put(dst,'location',l,st['frame']);put(dst,'rotation_quaternion',q,st['frame']);put(dst,'scale',s,st['frame'])
 a=ac.write_keys('Varangian_OneHand_Walk_R2 | '+obj.name,obj,dst);a.use_fake_user=True;ac.play(obj,a);prop_actions[obj.name]=a.name
for n in CAPES:
 o=bpy.data.objects[n]
 if o.data.shape_keys and o.data.shape_keys.animation_data:o.data.shape_keys.animation_data.action=None
 for k in o.data.shape_keys.key_blocks[1:]:k.value=0
sc.frame_start=0;sc.frame_end=60;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
out=H/f'Varangian_OneHand_Walk_R2_{KEY}_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
(H/f'cloak_source_{KEY}.json').write_text(json.dumps(dict(frame=1,chest_world=chest_rest,cloak=cloak)))
report=dict(variant=KEY,source=S['path'],source_sha256=S['sha256'],candidate=str(out),candidate_sha256=sha(out),action=action.name,prop_actions=prop_actions,frames=[0,60],fps=30,
 donor=fit['source'],donor_sha256=fit['source_sha256'],donor_action=fit['action'],setups=setups,
 limitations=['Cloak in this body file is the approved frame-1 rest shape held still; the walk cloak is a separate native Cloth bake.','In-place loop: runtime supplies travel; no game testing.'])
(H/f'build_checks_{KEY}.json').write_text(json.dumps(report,indent=1));print('ONEHAND_WALK_BODY_SAVED',KEY,report['candidate_sha256'],flush=True)
