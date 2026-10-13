"""Actual saved candidate leg guards: invalid authoring and native bypass refusal."""
import bpy,json,sys,math,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_stagger_r6';sys.path.insert(0,str(R/'art/varangian/review/danish_straight_legs_r5'));import controls
b=json.loads((O/'build_receipt_a.json').read_text());C=O/b['candidate'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig.animation_data.action=None;tests=[]
for side,setup in b['leg_profiles'].items():
 controls.validate(rig,setup);original={n:p.matrix_basis.copy() for n,p in rig.pose.bones.items()};hinge=rig.pose.bones[setup['controls']['Hinge']];saved=hinge.rotation_euler.copy();end=rig.pose.bones[setup['controls']['EndDriver']]
 for label,callback in [('unsafe hip',lambda:controls.set_pose(rig,setup,proximal=(80,0,0))),('NaN hip',lambda:controls.set_pose(rig,setup,proximal=(float('nan'),0,0))),('knee axial request',lambda:controls.set_pose(rig,setup,twist=10))]:
  try:callback()
  except ValueError:pass
  else:raise AssertionError(label)
  assert max(max(abs(x-y) for a,c in zip(original[n],p.matrix_basis) for x,y in zip(a,c)) for n,p in rig.pose.bones.items())==0;tests.append({'side':side,'name':label+' rejected without partial writes','passed':True})
 hinge.rotation_euler.y=.5;hinge.rotation_euler.z=.5;rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update();m=hinge.bone.convert_local_to_pose(hinge.matrix,hinge.bone.matrix_local,parent_matrix=hinge.parent.matrix,parent_matrix_local=hinge.parent.bone.matrix_local,invert=True).to_euler('XYZ');assert max(abs(m[i]) for i in [1,2])<1e-5;tests.append({'side':side,'name':'native off-axis knee bypass blocked','passed':True});hinge.rotation_euler=saved;bpy.context.view_layer.update()
 c=hinge.constraints[controls.ROT];c.mute=True
 try:controls.validate(rig,setup)
 except ValueError:pass
 else:raise AssertionError('Muted knee admitted')
 c.mute=False;tests.append({'side':side,'name':'muted knee guard refused','passed':True});old=c.max_x;c.max_x+=.2
 try:controls.validate(rig,setup)
 except ValueError:pass
 else:raise AssertionError('Widened knee admitted')
 c.max_x=old;tests.append({'side':side,'name':'widened knee guard refused','passed':True});controls.validate(rig,setup)
assert hashlib.file_digest(C.open('rb'),'sha256').hexdigest()==b['candidate_sha256'];(O/'leg_regression.json').write_text(json.dumps({'state':'COMPLETE_SAVED_NATIVE_LEG_REGRESSION','candidate_sha256':b['candidate_sha256'],'tests':tests,'limits':['Guard enforcement only; complete candidate geometry and visual review separate. Native scene never saved during failure injection.']},indent=2)+'\n');print('LEG_REGRESSION_PASS',len(tests),flush=True)
