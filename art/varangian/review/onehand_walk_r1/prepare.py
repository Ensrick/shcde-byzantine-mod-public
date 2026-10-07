"""Freeze the approved one-handed rest pose, calibrate native guarded legs, sample the human walk donor.
Never saves a source scene."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).absolute().parent;REV=Path(sys.argv[sys.argv.index('--')+1]);VAR=REV.parent;ART=VAR.parent;REPO=ART.parent
sys.path[:0]=[str(ART/'tools'),str(REV/'danish_straight_legs_r5')];import anim_cookbook as ac,controls
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();mat=lambda m:[list(r) for r in m]
SCENES={'sword':VAR/'composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend','axe':VAR/'composite_review/axe_shared_rest/outward_head_r2/varangian_axe_shared_rest_still.blend'}
EXPECT={'sword':'f601c05eb9771b3084c712abb931a94a7984714fc44b391e792dc90e16944b8e','axe':'ff9f862d6b4c0078d9c436324793f0d893a3093796f202d6f95765a7907540dd'}
WEAPON={'sword':'Varangian_Core_sword_shield_Weapon','axe':'Varangian_SharedRest_OneHand_Axe'}
SHIELD='Varangian_Core_sword_shield_Shield';CLASPS=['Chest clasp boss','Chest clasp disk','Chest clasp inset'];CAPES=['Broad shoulder drape and clasp fronts','Varangian back mantle | Corrective bake']
record=dict(scenes={},donor=None)
for key,path in SCENES.items():
 assert sha(path)==EXPECT[key],key
 bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
 frames={}
 for f in range(sc.frame_start,sc.frame_end+1):
  sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
  hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;spine=rig.matrix_world@rig.pose.bones['spine_03'].matrix
  w=bpy.data.objects[WEAPON[key]].evaluated_get(dg).matrix_world;s=bpy.data.objects[SHIELD].evaluated_get(dg).matrix_world
  frames[f]=dict(weapon_in_hand=mat(hand.inverted()@w),shield_in_forearm=mat(fore.inverted()@s),clasps_in_chest={c:mat(spine.inverted()@bpy.data.objects[c].evaluated_get(dg).matrix_world) for c in CLASPS})
 def spread(name):
  import numpy as np
  a=np.array([frames[f][name] for f in frames]) if name!='clasps' else None;return float(np.abs(a-a[0]).max())
 sc.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 pose={p.name:dict(q=list(p.rotation_quaternion),loc=list(p.location),scale=list(p.scale),mode=p.rotation_mode,matrix=mat(p.matrix)) for p in rig.pose.bones}
 rest={b.name:mat(b.matrix_local) for b in rig.data.bones};parents={b.name:(b.parent.name if b.parent else None) for b in rig.data.bones}
 bg=bpy.data.objects['Varangian_Armour_BG'];verts=ac.world_mesh(bg)[0]
 soles=json.loads((REV/'danish_straight_legs_r5/sole_regions.json').read_text());sole_local={}
 for side,reg in soles.items():
  inv=(rig.matrix_world@rig.pose.bones['foot_'+side].matrix).inverted();sole_local[side]={part:[list(inv@Vector(verts[i])) for i in reg[part+'_ids']] for part in ['toe','heel','all']}
 record['scenes'][key]=dict(path=str(path.relative_to(REPO)),sha256=sha(path),frame_range=[sc.frame_start,sc.frame_end],fps=sc.render.fps,rig_world=mat(rig.matrix_world),turn=dict(location=list(turn.location),rotation=list(turn.rotation_euler),scale=list(turn.scale)),
  rest_pose_frame=1,pose=pose,original_rest=rest,parents=parents,weapon=WEAPON[key],weapon_world=mat(bpy.data.objects[WEAPON[key]].evaluated_get(dg).matrix_world),shield_world=mat(bpy.data.objects[SHIELD].evaluated_get(dg).matrix_world),
  weapon_in_hand=frames[1]['weapon_in_hand'],shield_in_forearm=frames[1]['shield_in_forearm'],clasps_in_chest=frames[1]['clasps_in_chest'],
  loop_spread=dict(weapon_in_hand=spread('weapon_in_hand'),shield_in_forearm=spread('shield_in_forearm')),
  bg_vertices=len(verts),sole_local=sole_local,min_sole_z=float(min(verts[soles[s]['all_ids'],2].min() for s in soles)),
  cape_shape_keys={c:[k.name for k in bpy.data.objects[c].data.shape_keys.key_blocks][:3] for c in CAPES})
 print('REST_FROZEN',key,record['scenes'][key]['loop_spread'],record['scenes'][key]['min_sole_z'],flush=True)
# The shared body pose must be the same approved body in both loadouts.
import numpy as np
a,b=record['scenes']['sword'],record['scenes']['axe'];body_diff=max(float(np.abs(np.array(a['pose'][n]['matrix'])-np.array(b['pose'][n]['matrix'])).max()) for n in a['pose']);record['shared_body_pose_max_difference']=body_diff;print('SHARED_BODY_DIFF',body_diff,flush=True)
# Calibrate native guarded legs on the last opened copy (same rig rest in both; not saved).
neutral={s:rig.data.bones['foot_'+s].matrix_local.to_3x3() for s in ('r','l')}
for stem in ('thigh','calf','foot'):
 for side in ('r','l'):
  p=rig.pose.bones[stem+'_'+side];p.rotation_quaternion=(1,0,0,0);p.location=(0,0,0)
rig.animation_data_clear();bpy.context.view_layer.update()
before={o.name:ac.world_mesh(o)[0].copy() for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)}
setups={'leg_'+s:controls.install(rig,'leg',s,neutral[s]) for s in ('r','l')}
for n,m in before.items():
 after=ac.world_mesh(bpy.data.objects[n])[0];assert after.shape==m.shape
 if len(m):assert float(abs(after-m).max())<5e-6,n
native={}
for k,s in setups.items():
 names=list(s['controls'].values())+list(s['originals'])
 native[k]=dict(setup=s,bones={n:dict(rest=mat(rig.data.bones[n].matrix_local),parent=rig.data.bones[n].parent.name) for n in names},parent_pose={rig.data.bones[n].parent.name:mat(rig.pose.bones[rig.data.bones[n].parent.name].matrix) for n in names if rig.data.bones[n].parent.name not in names})
record['native']=native;record['controls_py_sha256']=sha(REV/'danish_straight_legs_r5/controls.py')
# Human donor: Quaternius UAL2 Walk_Carry_Loop (CC0), rest-aware transfer to a disposable proxy of the same rig.
proxy_file=VAR/'Varangian_Core.blend'
with bpy.data.libraries.load(str(proxy_file),link=False) as (src,dst):dst.objects=['Shared_Humanoid_CC0_Rig']
proxy=dst.objects[0];proxy.name='Walk human transfer diagnostic';bpy.context.collection.objects.link(proxy);proxy.parent=None;proxy.matrix_world=Matrix.Identity(4);proxy.animation_data_clear()
for p in proxy.pose.bones:
 for c in list(p.constraints):p.constraints.remove(c)
 p.matrix_basis=Matrix.Identity(4)
rest_diff=max(max(abs(x-y) for r1,r2 in zip(proxy.data.bones[n].matrix_local,Matrix(a['original_rest'][n])) for x,y in zip(r1,r2)) for n in a['original_rest']);record['proxy_rest_max_difference']=rest_diff;print('PROXY_REST_DIFF',rest_diff,flush=True)
known=set(bpy.data.objects);path=ART/'shared_humanoid/assets/UAL2_Standard.glb';assert sha(path)=='8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8'
bpy.ops.import_scene.gltf(filepath=str(path));src=next(o for o in bpy.data.objects if o not in known and o.type=='ARMATURE');action=bpy.data.actions['Walk_Carry_Loop'];ac.play(src,action)
retarget=ac.retarget_action(src,proxy,list(range(61)),'Onehand_Walk_Disposable_Transfer');ac.play(proxy,retarget);rows=[]
for i in range(121):
 t=i*.5;bpy.context.scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();rows.append(dict(frame=t,pose={p.name:dict(q=list(p.rotation_quaternion),loc=list(p.location),matrix=mat(p.matrix)) for p in proxy.pose.bones}))
record['donor']=dict(source=str(path.relative_to(REPO)),source_sha256=sha(path),licence='CC0-1.0 (art/shared_humanoid/assets/LICENSE_AnimationLibrary2.txt)',creator='Quaternius, Universal Animation Library 2',action='Walk_Carry_Loop',proxy_source=str(proxy_file.relative_to(REPO)),proxy_sha256=sha(proxy_file),frames=[0,60],fps=30)
(H/'donor_samples.json').write_text(json.dumps(dict(record['donor'],rows=rows)))
(H/'calibration.json').write_text(json.dumps(record))
print('PREPARED',len(rows),flush=True)
