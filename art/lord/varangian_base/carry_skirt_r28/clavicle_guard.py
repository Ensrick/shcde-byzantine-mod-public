"""Seal newly introduced proximal hinges independently of the R26 limb guard."""
import bpy,json,math
from mathutils import Matrix
def check_clavicles(rig,profile):
 assert json.loads(rig['R28_CLAVICLE_PROFILE'])==profile,'Clavicle authority changed'
 for name,d in profile.items():
  p=rig.pose.bones[name];assert p.bone.parent.name==d['parent']
  assert max(abs(a-b) for row,old in zip(p.bone.matrix_local,d['rest']) for a,b in zip(row,old))<2e-6
  side=name[-1];assert rig.data.bones['clavicle_'+side].parent.name==name
  assert p.rotation_mode=='XYZ' and tuple(p.lock_location)==(True,)*3 and tuple(p.lock_scale)==(True,)*3 and tuple(p.lock_rotation)==(True,False,True)
  assert max(abs(x) for x in p.location)<1e-7 and max(abs(x-1) for x in p.scale)<1e-7
  assert abs(p.rotation_euler.x)<1e-7 and abs(p.rotation_euler.z)<1e-7 and d['min_y']-1e-7<=p.rotation_euler.y<=d['max_y']+1e-7
  assert len(p.constraints)==3
  c=p.constraints.get('R28 sealed clavicle protraction');assert c and c.owner_space=='LOCAL' and not c.mute and c.influence==1 and c.use_transform_limit and c.euler_order=='XYZ'
  for axis in 'xyz':
   assert getattr(c,'use_limit_'+axis)
   assert abs(getattr(c,'min_'+axis)-(d['min_y'] if axis=='y' else 0))<1e-7
   assert abs(getattr(c,'max_'+axis)-(d['max_y'] if axis=='y' else 0))<1e-7
  for kind,value in [('LIMIT_LOCATION',0),('LIMIT_SCALE',1)]:
   c=next(x for x in p.constraints if x.type==kind);assert not c.mute and c.influence==1 and c.owner_space=='LOCAL'
   for a in 'xyz':assert getattr(c,'use_min_'+a) and getattr(c,'use_max_'+a) and getattr(c,'min_'+a)==value and getattr(c,'max_'+a)==value
 return {'status':'PASS sealed source clavicle hinges','bounds':'Unchanged conservative case envelope up to 30 degrees protraction, not clinical anatomy','controls':{n:list(rig.pose.bones[n].rotation_euler) for n in profile}}
