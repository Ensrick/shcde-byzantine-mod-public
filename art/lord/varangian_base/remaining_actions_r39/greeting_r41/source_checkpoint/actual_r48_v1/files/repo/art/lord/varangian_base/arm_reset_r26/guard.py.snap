"""Fail-closed source-arm protection for the R26 neutral-wrist carrying case.

Bounds are an authoring envelope, not clinical anatomy. Equipment fit and visible
skin still require saved-scene review. Never regenerate authority from a trial.
"""
import bpy,math,json
import numpy as np
from mathutils import Matrix
class ArmViolation(ValueError):pass
def require(x,msg):
 if not x:raise ArmViolation(msg)
def source_guard(rig,arm,reset):
 bind=reset['bind'];raw=bind['source_arm_raw'];names={g.index:g.name for g in arm.vertex_groups}
 require(raw['vertices']==[list(v.co) for v in arm.data.vertices],'Original arm mesh changed')
 require(raw['faces']==[list(p.vertices) for p in arm.data.polygons],'Original arm topology changed')
 require(raw['uv']==[[list(v.uv) for v in l.data] for l in arm.data.uv_layers],'Original arm UV changed')
 require(raw['weights']==[{names[g.group]:g.weight for g in v.groups} for v in arm.data.vertices],'Original source skin weights changed')
 for n,m in raw['rest'].items():require(np.max(np.abs(np.array(rig.data.bones[n].matrix_local)-m))<2e-6,'Source bind changed '+n)
 for n,a in bind['fingers'].items():
  p=rig.pose.bones[n];require(p.rotation_mode=='XYZ' and max(abs(x-y) for x,y in zip(p.rotation_euler,a))<1e-7,'Protected source fist changed '+n)
 bounds={};parents={}
 for side,d in bind['setup'].items():
  for role,n in d['controls'].items():bounds[n]=d['limits'][role]
  for n in d['originals']:bounds[n]=([0,0,0],[0,0,0])
  up,lo,hand=d['originals'];parents.update({up:d['controls']['Shoulder'],lo:d['controls']['Pronation'],hand:lo,d['controls']['Elbow']:up,d['controls']['Pronation']:d['controls']['Elbow']})
 for n,a in bind['fingers'].items():bounds[n]=([math.degrees(v) for v in a],[math.degrees(v) for v in a])
 for n,parent in parents.items():require(rig.data.bones[n].parent and rig.data.bones[n].parent.name==parent,'Protected hierarchy changed '+n)
 for n,(lo,hi) in bounds.items():
  p=rig.pose.bones[n];require(p.rotation_mode=='XYZ','Native rotation mode changed '+n);require(len(p.constraints)==3,'Missing/extra native constraint '+n)
  require(max(abs(x) for x in p.location)<1e-7 and max(abs(x-1) for x in p.scale)<1e-7,'Joint translated or stretched '+n)
  require(tuple(p.lock_location)==(True,)*3 and tuple(p.lock_scale)==(True,)*3,'Unlocked limb transform '+n)
  c=p.constraints.get('R26 sealed source-frame bounds');require(c and c.type=='LIMIT_ROTATION' and not c.mute and c.influence==1 and c.owner_space=='LOCAL' and c.euler_order=='XYZ' and c.use_transform_limit,'Missing/bypassed rotation guard '+n)
  for i,a in enumerate('xyz'):
   require(getattr(c,'use_limit_'+a) and abs(getattr(c,'min_'+a)-math.radians(lo[i]))<1e-6 and abs(getattr(c,'max_'+a)-math.radians(hi[i]))<1e-6,'Changed joint bounds '+n)
   require(math.isfinite(p.rotation_euler[i]) and math.radians(lo[i])-1e-7<=p.rotation_euler[i]<=math.radians(hi[i])+1e-7,'Raw pose outside bound '+n)
  for kind,value in [('LIMIT_LOCATION',0),('LIMIT_SCALE',1)]:
   c=next((c for c in p.constraints if c.type==kind),None);require(c and not c.mute and c.influence==1 and c.owner_space=='LOCAL','Bypassed transform guard '+n)
   for a in 'xyz':require(getattr(c,'use_min_'+a) and getattr(c,'use_max_'+a) and getattr(c,'min_'+a)==value and getattr(c,'max_'+a)==value,'Changed transform bounds '+n)
 modifiers=list(arm.modifiers);require(len(modifiers)==1 and modifiers[0].type=='ARMATURE' and modifiers[0].object==rig and modifiers[0].use_deform_preserve_volume,'Source arm has unexpected deformation modifier')
 bpy.context.view_layer.update();wrists={}
 if 'R26_BODY_RIG' in rig:
  require(rig.parent and rig.parent.name==rig['R26_BODY_RIG'] and rig.parent_type=='BONE' and rig.parent_bone=='spine_03','Arm rig detached from approved torso')
  mace=bpy.data.objects.get('Lord_Mace');require(mace and mace.parent==rig and mace.parent_type=='BONE' and mace.parent_bone=='hand_r','Mace detached from new palm rig')
  require(max(abs(float(v)-.93) for v in rig.matrix_world.to_scale())<2e-5,'Source arm rig scaled nonuniformly or resized')
 for side in ['r','l']:
  lo=rig.pose.bones['lowerarm_'+side].matrix.to_3x3().normalized();hand=rig.pose.bones['hand_'+side].matrix.to_3x3().normalized();a=Matrix(raw['rest']['lowerarm_'+side]).to_3x3();b=Matrix(raw['rest']['hand_'+side]).to_3x3();neutral=a.inverted()@b;delta=neutral.inverted()@lo.inverted()@hand;angle=math.degrees(delta.to_quaternion().angle);angle=min(angle,360-angle);require(angle<.05,'Wrist no longer at source neutral '+side);wrists[side]=angle
 return dict(status='PASS R26 source arm/rig/fist guard',wrist_delta_from_original_bind_deg=wrists,coverage='Original mesh/UV/weights, bind matrices, fingers, native hierarchy/constraints/raw bounds/no stretching, neutral wrist. Equipment/contact/complete action/cloth still require separate checks.')
