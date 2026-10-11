"""Separate equipped guard on approved E, immutable native source and original fists."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector,Quaternion
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_idle_r1'
S=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend';D=R/'art/shared_humanoid/assets/UAL1_Standard.glb'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(S)=='30ffec2cd260db4ac8986076091ec69e02679c704b438168fc024446f1d1cf12'
assert sha(D)=='69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997'
source_sha=sha(S);C=O/'candidate_g.blend';assert not C.exists();sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D));dr=next(o for o in bpy.data.objects if o.type=='ARMATURE');act=next(a for a in bpy.data.actions if a.name=='Idle_Loop');ac.play(dr,act)
body=['spine_01','spine_02','spine_03','neck_01','Head'];ds=bpy.context.scene;start,end=act.frame_range;donor=[]
for i in range(101):
 f=start+(end-start)*i/100;ds.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();donor.append({'frame':float(f),'pose':{n:list(dr.pose.bones[n].matrix_basis.to_quaternion()) for n in body}})
(O/'donor_samples_g.json').write_text(json.dumps({'source':D.relative_to(R).as_posix(),'source_sha256':sha(D),'action':act.name,'original_frame_range':[start,end],'fps':ds.render.fps,'rows':donor},indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};modes={b.name:b.rotation_mode for b in rig.pose.bones}
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world
co=[bpy.data.objects[n] for n in ['Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']];co += [o for o in bpy.data.objects if o.type=='MESH' and 'clasp' in o.name.lower() and not o.hide_render and o not in co];cm={o.name:chest0.inverted()@o.matrix_world for o in co};assert shield.parent_type=='BONE' and shield.parent_bone=='lowerarm_l'
rig.animation_data_clear()
for o in [weapon]+co:o.animation_data_clear();o.rotation_mode='QUATERNION'
keys={};pk={o.name:{} for o in [weapon]+co};prev={};pp={};obs=[];N=90
from mathutils.bvhtree import BVHTree
prekey=[]
def tree(name):
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(v,t,all_triangles=True)

def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([f,float(x)])
def rotate(n,axis,deg):
 b=rig.pose.bones[n];assert b.rotation_mode=='QUATERNION';bpy.context.view_layer.update();local=b.matrix.to_3x3().inverted()@Vector(axis);b.rotation_quaternion=b.rotation_quaternion@Quaternion(local,math.radians(deg));bpy.context.view_layer.update()
def flex(side,deg):
 s,e,w=[rig.pose.bones[n+'_'+side].head for n in ['upperarm','lowerarm','hand']];axis=(e-s).cross(w-e).normalized();rotate('lowerarm_'+side,axis,deg)
def guard():
 rotate('clavicle_r',(0,0,1),-3);rotate('upperarm_r',(1,0,0),-10);rotate('upperarm_r',(0,1,0),5);flex('r',70)
 rotate('clavicle_l',(0,0,1),0);rotate('upperarm_l',(1,0,0),-8);rotate('upperarm_l',(0,1,0),-3);flex('l',30)
def donorq(n,f):
 t=f/N*100;i=min(99,int(t));q=Quaternion(donor[i]['pose'][n]).slerp(Quaternion(donor[i+1]['pose'][n]),t-i);delta=Quaternion(donor[0]['pose'][n]).inverted()@q
 # Close the source's tiny endpoint mismatch gradually over the whole cycle.
 ending=Quaternion(donor[0]['pose'][n]).inverted()@Quaternion(donor[-1]['pose'][n]);delta=delta@Quaternion().slerp(ending,f/N).inverted();return Quaternion().slerp(delta,.55 if n.startswith('spine') else .25)
for i in range(N*2+1):
 f=i/2
 for n,m in base.items():rig.pose.bones[n].matrix_basis=m
 for n in body:rig.pose.bones[n].rotation_quaternion=rig.pose.bones[n].rotation_quaternion@donorq(n,f)
 guard();wave=math.sin(2*math.pi*f/N);lag=math.sin(2*math.pi*f/N-.25)+math.sin(.25)
 rotate('upperarm_r',(1,0,0),-.75*wave);flex('r',.9*lag);rotate('upperarm_l',(1,0,0),-.55*wave);flex('l',.7*lag)
 bpy.context.view_layer.update()
 for b in rig.pose.bones:
  assert b.rotation_mode==modes[b.name]
  if b.rotation_mode=='QUATERNION':
   q=b.rotation_quaternion.copy();q.make_compatible(prev.get(b.name,q));prev[b.name]=q.copy();add(keys,f'pose.bones["{b.name}"].rotation_quaternion',q,f)
  else:add(keys,f'pose.bones["{b.name}"].rotation_euler',b.rotation_euler,f)
  add(keys,f'pose.bones["{b.name}"].location',b.location,f);add(keys,f'pose.bones["{b.name}"].scale',b.scale,f)
 chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;targets={weapon.name:hand@mount};targets.update({n:chest@m for n,m in cm.items()})
 for o in [weapon]+co:
  o.matrix_world=targets[o.name];bpy.context.view_layer.update();q=o.rotation_quaternion.copy();q.make_compatible(pp.get(o.name,q));pp[o.name]=q.copy()
  for path,val in [('location',o.location),('rotation_quaternion',q),('scale',o.scale)]:add(pk[o.name],path,val,f)
 count=len(tree('Walk R2 cloak | Shoulder wrap').overlap(tree('Varangian_Armour_Torso')));prekey.append({'frame':f,'shoulder_wrap_armor_pairs':count});(O/'prekey_shoulder_g.json').write_text(json.dumps({'source_sha256':source_sha,'left_clavicle_world_z_delta_deg':0,'rows':prekey,'state':'FAILED' if count else 'AUTHORING_IN_PROGRESS'},indent=2)+'\n');assert count==0,('Actual shoulder pre-key contact',f,count)
 obs.append({'frame':f,'left_wrist':list(rig.matrix_world@rig.pose.bones['hand_l'].head),'right_wrist':list(rig.matrix_world@rig.pose.bones['hand_r'].head),'shield_center':list(shield.matrix_world.translation)})
ac.play(rig,ac.write_keys('Varangian sword alert idle R1',rig,keys))
for o in [weapon]+co:ac.play(o,ac.write_keys('Alert attached | '+o.name,o,pk[o.name]))
assert sha(S)==source_sha
sc.frame_start=0;sc.frame_end=N;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False)
(O/'build_receipt_g.json').write_text(json.dumps({'state':'PROPOSED_GUARD_CHECK_PENDING','source':S.relative_to(R).as_posix(),'source_sha256':sha(S),'candidate':C.name,'candidate_sha256':sha(C),'frames':[0,N],'fps':30,'kinematic_chest_objects':list(cm),'observations':obs,'reference':'Original UAL1 Idle_Loop small local spine/head deltas; upright feet/legs and equipped guarded arms locally adapted. No open hands/crouch transferred.','cloth':'Original fitted cloak follows actual chest kinematically, not fresh simulation.'},indent=2)+'\n');print('ALERT_A_SAVED',sha(C),flush=True)
