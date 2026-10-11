"""Articulate source clavicles instead of translating the whole arm assembly."""
from pathlib import Path
code=(Path(__file__).parent/'build.py').read_text()
injection='''
clavicle_controls={};clavicle_profile={}
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for side in ['l','r']:
 original=rig.data.edit_bones['clavicle_'+side];control=rig.data.edit_bones.new('Lord_R28_Clavicle_'+side);control.head=original.head;control.tail=control.head+Vector((0,0,.05));control.parent=original.parent;original.parent=control;clavicle_controls[side]=control.name
bpy.ops.object.mode_set(mode='OBJECT')
for side,name in clavicle_controls.items():
 p=rig.pose.bones[name];p.rotation_mode='XYZ';p.lock_location=(True,)*3;p.lock_scale=(True,)*3;p.lock_rotation=(True,False,True)
 for kind,value in [('LIMIT_LOCATION',0),('LIMIT_SCALE',1)]:
  c=p.constraints.new(kind);c.owner_space='LOCAL'
  for axis in 'xyz':setattr(c,'use_min_'+axis,True);setattr(c,'use_max_'+axis,True);setattr(c,'min_'+axis,value);setattr(c,'max_'+axis,value)
 c=p.constraints.new('LIMIT_ROTATION');c.name='R28 sealed clavicle protraction';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 for axis in 'xyz':setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,0);setattr(c,'max_'+axis,0)
 c.min_y=math.radians(-30 if side=='l' else 0);c.max_y=math.radians(0 if side=='l' else 30)
 clavicle_profile[name]=dict(min_y=c.min_y,max_y=c.max_y,rest=[list(r) for r in p.bone.matrix_local],parent=p.bone.parent.name)
rig['R28_CLAVICLE_PROFILE']=json.dumps(clavicle_profile)
rest={b.name:np.array(b.matrix_local) for b in rig.data.bones};parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
clavicle_indices={'l':len(lo),'r':len(lo)+1};lo.extend([math.radians(-30),0]);hi.extend([0,math.radians(30)])
def fk(v):
 transforms={};rotation={}
 for side,d in setup.items():
  for role,n in d['controls'].items():
   xyz=np.zeros(3)
   for a,i in idx[side][role]:xyz[a]=v[i]
   m=np.eye(4);m[:3,:3]=euler(xyz);rotation[n]=m
 for side,name in clavicle_controls.items():
  m=np.eye(4);m[:3,:3]=euler([0,v[clavicle_indices[side]],0]);rotation[name]=m
 def get(n):
  if n in transforms:return transforms[n]
  p=parents[n];base=rest[n] if p is None else get(p)@np.linalg.inv(rest[p])@rest[n];transforms[n]=base@rotation.get(n,np.eye(4));return transforms[n]
 for side in ['r','l']:get('hand_'+side)
 return transforms
def set_clavicles(v):
 for side,name in clavicle_controls.items():rig.pose.bones[name].rotation_euler=(0,v[clavicle_indices[side]],0)
source_guard(rig,arm,reset)
sys.path.insert(0,str(Path(__file__).parent));from clavicle_guard import check_clavicles
check_clavicles(rig,clavicle_profile)
'''
code=code.replace("oldhand=rig.matrix_world",injection+"\noldhand=rig.matrix_world",1)
code=code.replace("mount.translation.y-=.10;mount.translation.z-=.03;",'')
code=code.replace("current=np.array(json.loads((Path(__file__).parent/'SEED_FINAL.json').read_text())['parameters'])", "seed=json.loads((Path(__file__).parent/'SEED_FINAL.json').read_text())['parameters'];current=np.r_[seed[:10],[-.35,.35],seed[10:]]")
code=code.replace("bpy.context.view_layer.update();native=gk.world_mesh(arm)","set_clavicles(current);bpy.context.view_layer.update();native=gk.world_mesh(arm)")
code=code.replace("bpy.context.view_layer.update();newhand=rig.matrix_world", "set_clavicles(v);bpy.context.view_layer.update();newhand=rig.matrix_world")
code=code.replace("1000*max(0,er[2]-sr[2]+.18),1000*max(0,el[2]-sl[2]+.18)","800*max(0,er[2]-sr[2]+.12),800*max(0,el[2]-sl[2]+.12)")
code=code.replace("mount_translation_y_m=-.10,mount_translation_z_m=-.03", "mount_translation_y_m=0,mount_translation_z_m=0,clavicle_profile=clavicle_profile,clavicle_controls={n:list(rig.pose.bones[n].rotation_euler) for n in clavicle_controls.values()}")
code=code.replace("candidate=out/'Lord_R28_Tucked_Carry.blend'", "check_clavicles(rig,clavicle_profile);candidate=out/'Lord_R28_Tucked_Carry.blend'")
code=code.replace('rigid mount reseated. Original DQ guide calibrated', 'original rigid mount retained, source clavicles articulated. Original DQ guide calibrated')
exec(compile(code,str(Path(__file__).parent/'build.py'),'exec'),globals())
