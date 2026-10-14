"""Exercise actual migrated native arm guard before fitting or keying motion."""
import bpy,sys,json,hashlib,math,copy
import numpy as np
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/varangian/review_tools/axe_combat_idle_r1')];import migrate_e as migrate,arm_fk_e as arm_fk,arm_controls as arm
x=json.loads((O/'inventory.json').read_text());S=R/x['source'];bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig.animation_data.action=None;before={p.name:p.matrix.copy() for p in rig.pose.bones};profile=migrate.install(rig,x['profile']);tests=[];md=lambda a,b:max(abs(x-y) for ar,br in zip(a,b) for x,y in zip(ar,br));assert max(md(before[n],p.matrix) for n,p in rig.pose.bones.items())<3e-6
model=arm_fk.Arm(rig,profile,Matrix(x['props'][x['axe']['weapon_name']]['mount']));a=model.start();fk=model.fk(a);agreement=max(md(Matrix(fk[k].tolist()),rig.pose.bones[profile['names'][k]].matrix) for k in ['UpperDriver','LowerDriver','HandDriver']);assert agreement<3e-6,agreement;tests.append({'name':'Explicit attack migration preserves source pose; measured native FK matches actual chain','passed':True,'native_fk_error':agreement})
start=model.values(a);original={p.name:p.matrix_basis.copy() for p in rig.pose.bones};sh=rig.pose.bones[profile['names']['Shoulder']];el=rig.pose.bones[profile['names']['Elbow']];roll=rig.pose.bones[profile['names']['ForearmRoll']]
for name,change in [('shoulder cone',{'swing_x':math.pi}),('shoulder twist',{'twist':math.pi}),('folded elbow',{'flex_deg':140}),('hyperextended elbow',{'flex_deg':-5}),('forearm roll',{'forearm_roll_deg':100}),('NaN',{'swing_x':float('nan')})]:
 try:arm.set_request(rig,profile,{**start,**change})
 except ValueError:pass
 else:raise AssertionError(name)
 assert max(md(original[n],p.matrix_basis) for n,p in rig.pose.bones.items())==0;tests.append({'name':'Unsafe '+name+' request rejected before any pose writes','passed':True})
old=el.rotation_euler.copy();el.rotation_euler.y=.4;el.rotation_euler.z=.4;rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update();z=arm.observe(rig,profile);assert max(abs(z['elbow_control_euler'][i]) for i in [1,2])<1e-5;el.rotation_euler=old;rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update();tests.append({'name':'Native off-axis elbow bypass blocked','passed':True})
for n in [profile['names']['Elbow'],profile['names']['ForearmRoll']]:
 c=next(c for c in rig.pose.bones[n].constraints if c.type=='LIMIT_ROTATION');c.mute=True
 try:migrate.validate(rig,profile)
 except ValueError:pass
 else:raise AssertionError('Muted native guard admitted')
 c.mute=False;tests.append({'name':'Disabled '+n+' guard refused','passed':True})
c=next(c for c in el.constraints if c.type=='LIMIT_ROTATION');old=c.max_x;c.max_x+=.1
try:migrate.validate(rig,profile)
except ValueError:pass
else:raise AssertionError('Expanded hinge admitted')
c.max_x=old;tests.append({'name':'Post-calibration hinge widening refused','passed':True})
fc=rig.animation_data.drivers[0];old=fc.driver.expression;fc.driver.expression='1'
try:migrate.validate(rig,profile)
except ValueError:pass
else:raise AssertionError('Changed driver admitted')
fc.driver.expression=old;rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update();migrate.validate(rig,profile);tests.append({'name':'Altered native shoulder expression refused','passed':True})
(H/'ATTACK_PROFILE_E.json').write_text(json.dumps(profile,indent=2)+'\n');(O/'guard_regression_e.json').write_text(json.dumps({'state':'COMPLETE_PREAUTHOR_NATIVE_ATTACK_GUARD_REGRESSION','source_sha256':hashlib.file_digest(S.open('rb'),'sha256').hexdigest(),'tests':tests,'profile_scope':profile['scope'],'scene_saved':False,'limits':['Actual native calibration/enforcement tests only; no completed attack or universal clinical anatomy claim.']},indent=2)+'\n');print('ATTACK_NATIVE_GUARD_PASS',len(tests),agreement,flush=True)
