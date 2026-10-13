"""Reverse only the planted stagger via original bounded native leg controls."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_stagger_r6'
sys.path.insert(0,str(H));sys.path.insert(0,str(R/'art/varangian/review/danish_straight_legs_r5'))
import controls,stance,arm_controls as arm,geometry,guard_style
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
S=R/'art/varangian/review/sword_combat_guard_r5/candidate_a.blend';expected='c6739cbbba67d1b3a1d99490db1c9730d4bd530db41fbb4de969bc13db4e7872';assert sha(S)==expected
C=O/'candidate_a.blend';assert not C.exists();b=json.loads((S.parent/'build_receipt_a.json').read_text());profile=b['profile'];setups=b['leg_profiles']
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source=[]
for j in range(181):
 f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();source.append({'frame':f,'basis':{p.name:p.matrix_basis.copy() for p in rig.pose.bones},'shoulder':{k:rig.pose.bones[profile['names']['Shoulder']][k] for k in ['swing_x','swing_z','twist']}})
sc.frame_set(0);bpy.context.view_layer.update();targets={s:rig.matrix_world@rig.pose.bones['foot_'+s].matrix for s in 'lr'}
for side,matrix in targets.items():matrix.translation+=Vector((0,.18 if side=='l' else -.18,0))
rig.animation_data.action=None;keys={};previous={};first={};pre=[];starts=None
for row in source:
 f=row['frame'];sc.frame_set(int(f),subframe=f%1)
 for n,m in row['basis'].items():rig.pose.bones[n].matrix_basis=m
 for k,v in row['shoulder'].items():rig.pose.bones[profile['names']['Shoulder']][k]=v
 bpy.context.view_layer.update();leg,starts=stance.legs(rig,setups,targets,starts)
 observed=arm.validate(rig,profile,geometry.elbow_report(rig));style=guard_style.validate(rig,bpy.data.objects['Varangian_Core_sword_shield_Weapon'],b);current={}
 for p in rig.pose.bones:
  path='rotation_quaternion' if p.rotation_mode=='QUATERNION' else 'rotation_euler';value=getattr(p,path).copy()
  if path=='rotation_quaternion':value.make_compatible(previous.get(p.name,value));previous[p.name]=value.copy()
  for channel,val in [(path,value),('location',p.location),('scale',p.scale)]:current[f'pose.bones["{p.name}"].{channel}']=list(val)
 for k,v in row['shoulder'].items():current[f'pose.bones["{profile["names"]["Shoulder"]}"]["{k}"]']=[v]
 if f==0:first=current.copy()
 if f==90:current=first
 for path,val in current.items():
  for i,v in enumerate(val):keys.setdefault((path,i),[]).extend([f,float(v)])
 pre.append({'frame':f,'legs':leg,'arm':observed,'style':style})
 if f%15==0:print('REVERSED_STAGGER_PREKEY',f,{s:round(v['control_values']['flex'],1) for s,v in leg.items()},flush=True)
ac.play(rig,ac.write_keys('Varangian sword guard right foot forward R6',rig,keys));sc.frame_start=0;sc.frame_end=90;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update()
arm.validate(rig,profile,geometry.elbow_report(rig));assert sha(S)==expected;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True)
(O/'prekey_a.json').write_text(json.dumps({'state':'COMPLETE_NATIVE_PREKEY','rows':pre},indent=2)+'\n')
(O/'inherited_fit.json').write_bytes((S.parent/'inherited_fit.json').read_bytes())
result={**b,'state':'PROPOSED_SAVED_CHECK_PENDING','source':S.relative_to(R).as_posix(),'source_sha256':expected,'candidate':C.name,'candidate_sha256':sha(C),'allowed_pose_changes':[s['controls'][k] for s in setups.values() for k in ['Proximal','Hinge','End']],'allowed_translation_changes':[],'foot_targets':{s:[list(r) for r in m] for s,m in targets.items()},'source_action':'Protected R5 complete quiet loop; only six native leg control channels changed. All prop actions untouched.','stance':'Left foot180mm back/right180mm forward relative to R5; widths, orientations, heights and entire upper body/sword pose retained.','author_review':'PENDING; R5 sword pose accepted in current request'}
(O/'build_receipt_a.json').write_text(json.dumps(result,indent=2)+'\n');print('STAGGER_A_SAVED',sha(C),flush=True)
