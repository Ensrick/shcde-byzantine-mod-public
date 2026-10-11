"""Only right upper-arm orientation changes; original G complete timing/other bones.
Blade raised through the arm chain, original wrist/fingers and palm mount retained.
"""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_point_up_r2';S=R/'art/varangian/review/sword_alert_idle_r1/candidate_g.blend';H=Path(__file__).resolve().parent
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();expected='338c09b79a5854f8eae43adab93f735384ee614c7873808178f37e1129fcc4bd';assert sha(S)==expected
probe=json.loads((O/'probe2.json').read_text());selected=next(t for t in probe['trials'] if t['raise_deg']==65 and t['twist_deg']==-20 and t['flex_delta']==0);assert selected['eligible'];raise_axis=Vector(probe['raise_world_axis']);blade=Vector(probe['weapon_local_axis']);C=O/'candidate_a.blend';assert not C.exists()
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];modes={b.name:b.rotation_mode for b in rig.pose.bones};co=[bpy.data.objects[n] for n in json.loads((R/'art/varangian/review/sword_alert_idle_r1/build_receipt_g.json').read_text())['kinematic_chest_objects']];source=[]
for i in range(181):
 f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();source.append({'frame':f,'basis':{b.name:b.matrix_basis.copy() for b in rig.pose.bones}})
sc.frame_set(0);bpy.context.view_layer.update();mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;cm={o.name:chest.inverted()@o.matrix_world for o in co};rig.animation_data_clear()
for o in [weapon]+co:o.animation_data_clear();o.rotation_mode='QUATERNION'
def rotate(n,axis,deg):
 b=rig.pose.bones[n];bpy.context.view_layer.update();b.rotation_quaternion=b.rotation_quaternion@Quaternion(b.matrix.to_3x3().inverted()@axis,math.radians(deg));bpy.context.view_layer.update()
def tree(name):
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(v,t,all_triangles=True)
def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([f,float(x)])
keys={};pk={o.name:{} for o in [weapon]+co};prev={};pp={};prekey=[]
for source_row in source:
 f=source_row['frame']
 for n,m in source_row['basis'].items():rig.pose.bones[n].matrix_basis=m
 rotate('upperarm_r',raise_axis,65);weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();axis=(weapon.matrix_world.to_3x3()@blade).normalized();rotate('upperarm_r',axis,-20)
 for b in rig.pose.bones:
  assert b.rotation_mode==modes[b.name]
  if b.rotation_mode=='QUATERNION':
   q=b.rotation_quaternion.copy();q.make_compatible(prev.get(b.name,q));prev[b.name]=q.copy();add(keys,f'pose.bones["{b.name}"].rotation_quaternion',q,f)
  else:add(keys,f'pose.bones["{b.name}"].rotation_euler',b.rotation_euler,f)
  add(keys,f'pose.bones["{b.name}"].location',b.location,f);add(keys,f'pose.bones["{b.name}"].scale',b.scale,f)
 targets={weapon.name:(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount};targets.update({n:(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@m for n,m in cm.items()})
 for o in [weapon]+co:
  o.matrix_world=targets[o.name];bpy.context.view_layer.update();q=o.rotation_quaternion.copy();q.make_compatible(pp.get(o.name,q));pp[o.name]=q.copy()
  for path,val in [('location',o.location),('rotation_quaternion',q),('scale',o.scale)]:add(pk[o.name],path,val,f)
 direction=(weapon.matrix_world.to_3x3()@blade).normalized();elev=math.degrees(math.asin(max(-1,min(1,direction.z))));pairs=len(tree('Walk R2 cloak | Shoulder wrap').overlap(tree('Varangian_Armour_Torso')));prekey.append({'frame':f,'elevation_deg':elev,'shoulder_wrap_armor_pairs':pairs});assert elev>=60 and pairs==0,(f,elev,pairs)
ac.play(rig,ac.write_keys('Varangian sword alert point up R2',rig,keys))
for o in [weapon]+co:ac.play(o,ac.write_keys('Point up attached | '+o.name,o,pk[o.name]))
sc.frame_start=0;sc.frame_end=90;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();assert sha(S)==expected;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False)
(O/'prekey_a.json').write_text(json.dumps({'source_sha256':expected,'rows':prekey,'state':'COMPLETE_PREKEY_POINT_UP_AND_SHOULDER_SURFACES'},indent=2)+'\n')
(O/'build_receipt_a.json').write_text(json.dumps({'state':'PROPOSED_POINT_UP_CHECK_PENDING','source':S.relative_to(R).as_posix(),'source_sha256':expected,'candidate':C.name,'candidate_sha256':sha(C),'frames':[0,90],'fps':30,'kinematic_chest_objects':list(cm),'weapon_local_axis':list(blade),'local_hilt_end':probe['local_hilt_end'],'local_tip':probe['local_tip'],'selected_static_trial':selected,'changed_channels':['upperarm_r rotation only; weapon follows unchanged palm mount'],'reference':'G original Quaternius Idle_Loop body/left arm/timing retained. Upward equipped guard locally adapted through right shoulder, not a new donor transfer.','cloth':'Source fitted cloak unchanged chest-relative, kinematic transport; no fresh simulation.'},indent=2)+'\n');print('POINT_UP_A_SAVED',sha(C),flush=True)
