"""Bounded full-motion transfer onto the approved fitted scale actor."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r93')]
import guard as g
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
S=json.loads((H.parent/'design_r97/scene_receipt.json').read_text())
ACTOR='Mameluke_R92_Cataphract_Assembly_Rig';HORSE='AnimalArmature'
SWORD='Mameluke_Sabre_Roll_Corrected_R10';SHIELD='Mameluke_Seljuk_Eagle_Shield_R28'
HEAD='CC0_Head_Only';TORSO='Mameluke_R88_Cataphract_R83_Full_Original_Torso'
CHAIN=['spine_01','spine_02','spine_03','neck_01','Head']
TRANSFER=CHAIN+['lowerarm_l','CAT_R1_ARM_R_Hinge']
SOURCE_TRANSFER=CHAIN+['MAM_R19_ARM_L_Hinge','CAT_R1_ARM_R_Hinge']
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'))
import controls
assert g.sha(R/'art/cataphract/candidates/right_arm_guard_r1/controls.py')=='71b6a505d685777c09663d352be7ea033575d8481d5d8d358f30f8448405e82f'
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r99')
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a)
  w=np.array(e.matrix_world);a=a.reshape(-1,3)
  return a@w[:3,:3].T+w[:3,3]
 finally:e.to_mesh_clear()
def err(a,b):return float(np.max(np.abs(np.array(a)-np.array(b))))
def frame(f):bpy.context.scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
def snapshot():
 return dict(meshes={o.name:g.geo(o) for o in bpy.context.scene.objects if o.type=='MESH'},materials={m.name:c.material_hash(m) for m in bpy.data.materials},actions=g.actions(),constraints={o.name:g.digest([(b.name,b.rotation_mode,[(q.name,q.type,q.mute,q.influence,[(k,g.value(getattr(q,k))) for k in ['min_x','min_y','min_z','max_x','max_y','max_z','owner_space','target_space','subtarget'] if hasattr(q,k)]) for q in b.constraints]) for b in o.pose.bones]) for o in bpy.context.scene.objects if o.type=='ARMATURE'},rest={o.name:g.rest(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file})
def verify_protected(before):
 after=snapshot()
 for k in before:
  for name,value in before[k].items():assert after[k][name]==value,('Protected data changed',k,name)
 return {k:len(v) for k,v in before.items()}
def key(ob,f,previous):
 ident=ob.id_data.name+'|'+ob.name
 if ob.rotation_mode=='QUATERNION':
  if ident in previous:ob.rotation_quaternion.make_compatible(previous[ident])
  previous[ident]=ob.rotation_quaternion.copy();rot='rotation_quaternion'
 elif ob.rotation_mode=='AXIS_ANGLE':rot='rotation_axis_angle'
 else:
  if ident in previous:ob.rotation_euler.make_compatible(previous[ident])
  previous[ident]=ob.rotation_euler.copy();rot='rotation_euler'
 for p in ['location',rot,'scale']:ob.keyframe_insert(p,frame=f)
def fitted_walk():
 receipt=json.loads((H.parent/'design_r83/scene_receipt.json').read_text());assert g.sha(receipt['scene'])==receipt['scene_sha256']
 names=receipt['new_display_objects']+['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
 assert len(names)==5
 slots=[bpy.data.objects[n].material_slots[0].material for n in ['Cataphract_R7_Hind_Quarter_Armor','Cataphract_R10_Hind_Leather_Hem','Cataphract_R6_Front_Quarter_Armor','Cataphract_R15_Split_Front_Leather_Hem','Mameluke_R56_Saddle_Rear_Coverage_Underlap']]
 # Blender replaces requested strings in this list with loaded Object values.
 # Retain an independent name list for stable JSON/contact/palette routing.
 with bpy.data.libraries.load(receipt['scene'],link=False) as (src,dst):dst.objects=list(names)
 mapping={}
 for i,(ob,mat) in enumerate(zip(dst.objects,slots)):
  assert ob is not None and ob.parent is None and len(ob.material_slots)==1
  ob.name='Mameluke_R99_Walk_'+['Rear','Rear_Trim','Front','Front_Trim','Saddle_Underlap'][i]
  bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;ob.hide_set(False)
  ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat;mapping[names[i]]=ob.name
 hide=json.loads((H.parent/'design_r82/scene_receipt.json').read_text())['hidden_originals']+['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
 for name in hide:bpy.data.objects[name].hide_render=True
 return mapping,hide
def prepare(kind):
 assert kind=='idle' and g.sha(S['scene'])==S['scene_sha256']
 cap=json.loads((H/'capture_receipt.json').read_text())
 # NPZ indexing lazily unpacks a whole bank on each get. Cache each once.
 with np.load(cap[kind]['cache']) as bank:d={k:bank[k] for k in bank.files}
 relaxed=json.loads((H/'intake.json').read_text())['relaxed_reference']
 assert g.sha(relaxed['source'])==relaxed['sha256'] and g.sha(relaxed['cache'])==relaxed['cache_sha256']
 with np.load(relaxed['cache']) as bank:idle={k:bank[k] for k in bank.files}
 assert g.sha(cap[kind]['cache'])==cap[kind]['cache_sha256']
 bpy.ops.wm.open_mainfile(filepath=S['scene']);frame(1)
 r=bpy.data.objects[ACTOR];h=bpy.data.objects[HORSE];w=bpy.data.objects[SWORD];sh=bpy.data.objects[SHIELD]
 source_names=list(d['rider_names']);horse_names=list(d['horse_names']);initial_names=list(idle['rider_names'])
 assert source_names==initial_names
 for i,n in enumerate(source_names):
  if n in r.data.bones:assert err(r.data.bones[n].matrix_local,d['rider_rest'][i])<2e-6,(n,'actual rest mismatch')
 assert list(h.pose.bones.keys())==horse_names
 assert max(err(h.data.bones[n].matrix_local,d['horse_rest'][i]) for i,n in enumerate(horse_names))<2e-6
 assert g.geo(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])==cap[kind]['horse_geometry_signature']
 before=snapshot()
 base={b.name:b.matrix_basis.copy() for b in r.pose.bones};rig0=r.matrix_world.copy()
 seat0=h.matrix_world@h.pose.bones['Torso2'].matrix
 mounts={SWORD:(r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@w.matrix_world,SHIELD:(r.matrix_world@r.pose.bones['lowerarm_l'].matrix).inverted()@sh.matrix_world}
 fingers=[n for n in base if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)==40
 # Retain the fitted R93 anatomy; transfer only the approved torso/elbow deltas.
 initial={n:Matrix(idle['rider'][0,i]) for i,n in enumerate(initial_names)}
 changing={n for i,n in enumerate(source_names) if np.max(np.abs(d['rider'][:,i]-idle['rider'][0,i]))>2e-5}
 assert changing.issubset(set(SOURCE_TRANSFER)),('Unexpected arm/finger/leg motion; do not invent retarget',changing)
 assert r.pose.bones['lowerarm_l'].parent.name=='upperarm_l' and not r.pose.bones['lowerarm_l'].constraints
 upper=r.pose.bones['upperarm_l'];lower=r.pose.bones['lowerarm_l']
 u=upper.matrix.to_3x3().col[1].normalized();f=lower.matrix.to_3x3().col[1].normalized()
 bend=u.cross(f);assert bend.length>.1,'No calibrated existing elbow bend plane'
 bend.normalize();left_axis=lower.matrix.to_quaternion().inverted()@bend
 left_flex=u.angle(f)
 profile=json.loads(r['cataphract_arm_guard_setup']);controls.validate(r,profile)
 for o in [r,h,w,sh]:
  if o.animation_data:o.animation_data.action=None
 for a in bpy.data.actions:a.use_fake_user=True
 display,hidden=fitted_walk() if kind=='walk' else ({},[])
 # Native lower-neck boundary: identify actual neck-weighted surface vertices.
 head=bpy.data.objects[HEAD];gi=head.vertex_groups['neck_01'].index
 weighted=[v.index for v in head.data.vertices if any(q.group==gi and q.weight>.7 for q in v.groups)]
 assert len(weighted)>25
 hp=surface(head);neck_ids=sorted(weighted,key=lambda i:hp[i,2])[:24]
 return dict(kind=kind,d=d,cap=cap,profile=profile,left_axis=left_axis,left_flex=left_flex,r=r,h=h,w=w,sh=sh,base=base,rig0=rig0,seat0=seat0,mounts=mounts,fingers=fingers,initial=initial,source_names=source_names,horse_names=horse_names,before=before,display=display,hidden=hidden,neck_ids=neck_ids,lengths={b.name:b.length for b in r.pose.bones})

def left_delta(x,i):
 n='MAM_R19_ARM_L_Hinge';current=Matrix(x['d']['rider'][i,x['source_names'].index(n)]).to_euler('XYZ');initial=x['initial'][n].to_euler('XYZ')
 assert max(abs(current[j]-initial[j]) for j in [1,2])<2e-6,'Source is not a pure elbow hinge'
 return current.x-initial.x

def expected_rotation(x,n,i):
 if n=='lowerarm_l':return x['base'][n].to_quaternion()@Quaternion(x['left_axis'],left_delta(x,i))
 source=Matrix(x['d']['rider'][i,x['source_names'].index(n)])
 return source.to_quaternion()@x['initial'][n].to_quaternion().inverted()@x['base'][n].to_quaternion()
def pose(x,i):
 d=x['d'];r=x['r'];h=x['h'];frame(float(d['phases'][i]))
 h.matrix_world=Matrix(d['horse_world'][i])
 for j,n in enumerate(x['horse_names']):h.pose.bones[n].matrix_basis=Matrix(d['horse'][i,j])
 for n,m in x['base'].items():r.pose.bones[n].matrix_basis=m
 for n in TRANSFER:
  loc,rot,scale=x['base'][n].decompose()
  r.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,expected_rotation(x,n,i),scale)
 bpy.context.view_layer.update()
 seat=h.matrix_world@h.pose.bones['Torso2'].matrix
 r.matrix_world=seat@x['seat0'].inverted()@x['rig0'];bpy.context.view_layer.update()
 x['w'].matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@x['mounts'][SWORD]
 x['sh'].matrix_world=(r.matrix_world@r.pose.bones['lowerarm_l'].matrix)@x['mounts'][SHIELD]
 bpy.context.view_layer.update()
def audit(x,i):
 r,h=x['r'],x['h'];d=x['d']
 controls.validate(r,x['profile'])
 for b in r.pose.bones:
  for constraint in b.constraints:
   if constraint.type=='LIMIT_ROTATION':
    for j,axis in enumerate('xyz'):
     if getattr(constraint,'use_limit_'+axis):assert getattr(constraint,'min_'+axis)-2e-6<=b.rotation_euler[j]<=getattr(constraint,'max_'+axis)+2e-6,(b.name,axis,'native request outside original limits')
 row={'frame':float(d['phases'][i]),'unchanged_limb_finger_basis_error':max(err(r.pose.bones[n].matrix_basis,m) for n,m in x['base'].items() if n not in TRANSFER),
  'horse_surface_error_m':err(surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']),d['horse_surface'][i]),
  'saber_mount_error':err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@x['w'].matrix_world,x['mounts'][SWORD]),
  'shield_mount_error':err((r.matrix_world@r.pose.bones['lowerarm_l'].matrix).inverted()@x['sh'].matrix_world,x['mounts'][SHIELD]),
  'approved_rotation_delta_error':max(err(r.pose.bones[n].matrix_basis.to_quaternion().to_matrix(),expected_rotation(x,n,i).to_matrix()) for n in TRANSFER),
  'actual_left_elbow_flex_error':abs(r.pose.bones['upperarm_l'].matrix.to_3x3().col[1].angle(r.pose.bones['lowerarm_l'].matrix.to_3x3().col[1])-x['left_flex']-left_delta(x,i)),
  'source_relative_native_bone_length_error_m':max(abs(b.length-x['lengths'][b.name]) for b in r.pose.bones),
  'protected_scale_error':max(err(r.pose.bones[n].scale,m.decompose()[2]) for n,m in x['base'].items()),
  'all_joint_translation_error_m':max(err(r.pose.bones[n].location,m.translation) for n,m in x['base'].items()),
  'neck_head_local_translation_error_m':max(err(r.pose.bones[n].location,x['base'][n].translation) for n in ['neck_01','Head'])}
 # Actual head/body surfaces, not a convenient hidden torso or empty selector.
 hp=surface(bpy.data.objects[HEAD]);e=bpy.data.objects[TORSO].evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 try:
  verts=[e.matrix_world@v.co for v in me.vertices];polys=[list(p.vertices) for p in me.polygons];tree=BVHTree.FromPolygons(verts,polys)
  ds=[tree.find_nearest(Vector(hp[k]))[3] for k in x['neck_ids']];row['actual_lower_neck_collar_distance_m']={'minimum':min(ds),'mean':sum(ds)/len(ds),'maximum':max(ds),'nonempty_vertices':len(ds)}
 finally:e.to_mesh_clear()
 row['saber_floor_m']=float(surface(x['w'])[:,2].min())
 assert max(v for k,v in row.items() if isinstance(v,float) and k.endswith(('error','error_m')))<2e-5,row
 assert row['saber_floor_m']>-.002,row
 return row
