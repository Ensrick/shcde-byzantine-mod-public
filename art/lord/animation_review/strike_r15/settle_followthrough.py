"""Complete the isolated downstroke with body-led settling, not extra arm pull.

Preserve the authored f0..35 swing. After impact the existing body/backstep
settles; both arm configurations stay at their native f35 angles and the mace
follows the hands. Do not stretch joints, rotate fingers or relax contact limits.
"""
from pathlib import Path
import copy
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'))
import left_controls as lc,right_controls as rc
meta=json.loads((ROOT/'early_shoulder_motion_report.json').read_text())
data=json.loads((ROOT/'targets_early_shoulder.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256'] and meta['last_authored_valid_frame']==35
scene.frame_set(35);bpy.context.view_layer.update()
draft=rig.animation_data.action.copy();draft.name='Lord_R15_Shoulder_Led_Downstroke';draft.use_fake_user=True;ac.play(rig,draft)
weapon=bpy.data.objects['Lord_Drawn_Spathion'];ac.play(weapon,weapon.animation_data.action.copy())
controlNames={n for s in 'lr' for n in data['frames'][0]['arms'][s]['setup']['names'].values()}
bases={n:rig.pose.bones[n].matrix_basis.copy() for n in controlNames}
def palm(s):return bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(data['frames'][0]['arms'][s]['palm_hand_local_m']))
sourcePalm=palm('l');W=weapon.matrix_world.copy();chestQ=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion()
leftSocket=W.inverted()@sourcePalm
history=copy.deepcopy(meta['samples'][:36]);assert all(r['arms'].get(s) is not None for r in history for s in 'lr')
sourceW=Matrix(data['frames'][0]['weapon_world_matrix'])
rightSocket=sourceW.inverted()@Vector(data['frames'][0]['arms']['r']['desired_palm_world'])-Vector((0,0,.10))
for f in range(36,45):
 scene.frame_set(f)
 for n,M in bases.items():
  pb=rig.pose.bones[n];pb.matrix_basis=M
  for prop in ['location','rotation_euler','scale']:pb.keyframe_insert(prop,frame=f)
 bpy.context.view_layer.update()
 currentQ=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion()
 delta=math.degrees(chestQ.rotation_difference(currentQ).angle)
 assert min(delta,360-delta)<5,('Settling has a substantial new chest turn',f,delta)
 # Retain the small existing chest turn as well as its translation. Both arms
 # remain at their fixed native joint angles; the weapon follows their parent.
 goal=(currentQ@chestQ.inverted()).to_matrix().to_4x4()@W
 goal.translation=palm('l')-goal.to_3x3()@leftSocket;weapon.matrix_world=goal
 assert (palm('r')-goal@rightSocket).length<.004,('Settling loses the upper grip',f)
 for prop in ['location','rotation_quaternion','scale']:weapon.keyframe_insert(prop,frame=f)
 row=copy.deepcopy(history[-1]);row.update(frame=f,phase=1.0,stage='body-led settling; fixed native arm angles',settling_chest_turn_deg=min(delta,360-delta))
 for s,module in [('l',lc),('r',rc)]:row['arms'][s]['profiles']=module.measure(rig,data['frames'][0]['arms'][s]['setup'])
 history.append(row)
for owner in [rig,weapon]:
 for fc in ac.channelbag(owner.animation_data.action).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
protected=data['protected'];j=joints();fingers=[n for n in protected['joints'] if any(n.startswith(d+'_') for d in ['thumb','index','middle','ring','pinky'])]
assert len(fingers)==40 and all(j[n]==protected['joints'][n] for n in fingers)
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
scene.frame_end=44;scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
out=ROOT/'Lord_R15_Shoulder_Led_Downstroke.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
meta.update(candidate_sha256=sha(out),action=draft.name,downstroke_samples_complete=True,last_authored_valid_frame=44,samples=history,
 scope='isolated downstroke and body-led settling; return-to-ready not authored',
 preserved_swing_scene_sha256=meta['candidate_sha256'],body_followthrough='f36..44 retain native f35 arm configuration while the existing body/backstep settles; no additional downward arm pull',
 author_review='not_reviewed',coverage='authoring preservation and settling grip check only; reopened half-frame/contact and multi-angle motion review pending')
(ROOT/'settled_motion_report.json').write_text(json.dumps(meta,indent=2))
print('## Body-led settling saved',meta['candidate_sha256'],flush=True)
