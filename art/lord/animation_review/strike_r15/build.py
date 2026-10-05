"""Bake coordinated body, native arms and rigid held mace to a separate action."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls
data=json.loads((ROOT/'targets_fitted.json').read_text());fits=json.loads((ROOT/'fit.json').read_text())['frames'];assert sha(bpy.data.filepath)==data['body_sha256']
original=rig.animation_data.action;original.use_fake_user=True;draft=original.copy();draft.name='Lord_R15_Descending_Strike_Backstep';draft.use_fake_user=True;ac.play(rig,draft)
visibility={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
for name in visibility:bpy.data.objects[name].hide_viewport=True
bpy.context.view_layer.update()
arm_names=set()
for s,c in data['frames'][0]['arms'].items():arm_names.update(c['setup']['names'].values());arm_names.update([part+'_'+s for part in ['upperarm','lowerarm','hand']])
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in arm_names):ac.channelbag(draft).fcurves.remove(fc)
for s,module in [('l',lc),('r',rc)]:controls.configure(module,rig,data['frames'][0]['arms'][s]['setup'],apply=True)
weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.rotation_mode='QUATERNION';previous=None;checks=[]
for target,fit in zip(data['frames'],fits):
 f=target['frame'];assert fit['frame']==f;scene.frame_set(f);bpy.context.view_layer.update();profiles={};errors={}
 for s,module in [('l',lc),('r',rc)]:
  c=target['arms'][s];r=fit['arms'][s];profiles[s]=module.set_pose(rig,c['setup'],**r['controls'])
  point=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']));errors[s]=(point-Vector(c['desired_palm_world'])).length;assert errors[s]<.002
  for n in c['setup']['names'].values():
   for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=f)
 W=Matrix(target['weapon_world_matrix']);weapon.matrix_world=W;q=weapon.rotation_quaternion
 if previous and previous.dot(q)<0:q.negate();weapon.rotation_quaternion=q
 previous=q.copy()
 for prop in ['location','rotation_quaternion','scale']:weapon.keyframe_insert(prop,frame=f)
 checks.append({'frame':f,'palms':errors,'profiles':profiles})
 if f%10==0:print('## Bake strike frame',f,flush=True)
for owner in [rig,weapon,bpy.data.objects['Lord_R43_Settled_Cape']]:
 for fc in ac.channelbag(owner.animation_data.action).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
for name,hidden in visibility.items():bpy.data.objects[name].hide_viewport=hidden
scene.frame_start=0;scene.frame_end=44;scene.frame_set(0);bpy.context.view_layer.update();protected=data['protected']
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
target=ROOT/'Lord_R15_Descending_Strike_Backstep.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
(ROOT/'manifest.json').write_text(json.dumps({'source_sha256':data['source_sha256'],'candidate_sha256':sha(target),'action':draft.name,'frames':[0,44],'fps':30,
 'protected':protected,'allowed_joints':sorted(set(data['allowed_body_joints'])|arm_names),'checks':checks,'scripts_sha256':{str(p):sha(p) for p in [F,ROOT/'prepare.py',ROOT/'refine_arc.py',ROOT/'fit_coupled.py',ROOT/'fit_arm_driven.py',ROOT/'controls.py',ROOT/'exact_entry.py',ROOT/'refresh_body.py']},
 'author_review':'pending','game_installation':'none','scope':'author-directed downstroke/backstep through lowered follow-through; return to ready not yet authored','cape':'frozen mesh follows chest rigidly; no rebaked cloth simulation'},indent=2))
print('## Strike scene saved',sha(target),flush=True)
