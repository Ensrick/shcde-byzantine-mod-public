"""Actual saved failed and corrected rigs; native limit/refusal fixtures, no save."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';sys.path.insert(0,str(H));import arm_controls as arm;import geometry;import guard_style
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();failed=R/'art/varangian/review/sword_alert_point_up_r2/candidate_a.blend';candidate=O/'candidate_b.blend';build=json.loads((O/'build_receipt_b.json').read_text());profile=build['profile'];tests=[]
def load(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();return bpy.context.scene,bpy.data.objects['Shared_Humanoid_CC0_Rig']
sc,rig=load(failed);s,e,w=[rig.matrix_world@rig.pose.bones[n].head for n in ['upperarm_r','lowerarm_r','hand_r']];out=(rig.matrix_world.to_3x3()@(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head)).normalized();old={'elbow_outward_m':(e-s).dot(out),'flex_deg':math.degrees((e-s).angle(w-e)),'arm_constraints':sum(len(rig.pose.bones[n].constraints) for n in ['upperarm_r','lowerarm_r','hand_r']),'elbow_geometry':geometry.elbow_report(rig)};assert old['elbow_outward_m']<0 and old['flex_deg']>100 and old['arm_constraints']==0;tests.append({'name':'actual rejected R2 rig RED','passed':True,'observed':old,'old_checker_reported_no_failures':not json.loads((failed.parent/'manifest_a.json').read_text())['failures']})
previous=R/'art/varangian/review/sword_alert_arm_guard_r3/candidate_b.blend';previous_build=json.loads((previous.parent/'build_receipt_b.json').read_text());sc,rig=load(previous);prior=guard_style.observe(rig,bpy.data.objects['Varangian_Core_sword_shield_Weapon'],previous_build)
try:guard_style.validate(rig,bpy.data.objects['Varangian_Core_sword_shield_Weapon'],previous_build)
except ValueError:tests.append({'name':'actual author-rejected R3 equipped guard fails coupled style gates RED','passed':True,'observed':prior,'source_sha256':sha(previous)})
else:raise AssertionError('New gates admit old rejected R3 guard')
sc,rig=load(candidate);pb=rig.pose.bones[profile['names']['Shoulder']];eb=rig.pose.bones[profile['names']['Elbow']];rb=rig.pose.bones[profile['names']['ForearmRoll']];roll=rb.rotation_euler.y;base={n:pb[n] for n in ['swing_x','swing_z','twist']};flex=arm.observe(rig,profile)['flex_deg'];baseline=arm.validate(rig,profile,geometry.elbow_report(rig));tests.append({'name':'actual saved candidate guard GREEN','passed':True,'observed':baseline})
def refresh():rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update()
def reset():
 for n,v in base.items():pb[n]=v
 eb.rotation_euler=(math.radians(flex-profile['neutral_flex_deg']),0,0);rb.rotation_euler=(0,roll,0);refresh()
def refused(name,callback):
 try:callback()
 except (ValueError,KeyError):tests.append({'name':name,'passed':True});return
 raise AssertionError('Did not refuse '+name)
refused('pre-key request outside shoulder cone refused',lambda:arm.set_request(rig,profile,{**base,'swing_x':2.,'flex_deg':flex}))
assert all(pb[n]==base[n] for n in base);tests.append({'name':'invalid authoring request has no partial writes','passed':True})
pb['swing_x']=2.;pb['swing_z']=2.;refresh();x=arm.observe(rig,profile);assert x['swing_deg']<=80.001 and x['swing_deg']>79.99;tests.append({'name':'native combined swing bypass capped on80deg cone','passed':True,'observed_deg':x['swing_deg']});reset()
pb['twist']=2.;refresh();x=arm.observe(rig,profile);assert 39.99<=x['twist_deg']<=40.001;tests.append({'name':'native axial twist bypass capped at40deg','passed':True,'observed_deg':x['twist_deg']});reset()
eb.rotation_euler.y=.5;eb.rotation_euler.z=.5;refresh();x=arm.observe(rig,profile);assert max(abs(x['elbow_control_euler'][i]) for i in [1,2])<1e-5;tests.append({'name':'native off-axis elbow bend blocked','passed':True});reset()
eb.rotation_euler.x=math.radians(180-profile['neutral_flex_deg']);refresh();x=arm.observe(rig,profile);assert 124.99<=x['flex_deg']<=125.001;tests.append({'name':'native elbow hyperflex bypass capped at125deg','passed':True,'observed_deg':x['flex_deg']});refused('alert pre-key rejects125deg maximum mechanical bend',lambda:arm.validate(rig,profile));reset()
c=eb.constraints['R4 single elbow hinge'];c.mute=True;refused('disabled hinge guard refused',lambda:arm.validate(rig,profile));c.mute=False;refresh()
oldmax=c.max_x;c.max_x+=.2;refused('expanded hinge bounds refused',lambda:arm.validate(rig,profile));c.max_x=oldmax;refresh()
oldexpression=rig.animation_data.drivers[0].driver.expression;rig.animation_data.drivers[0].driver.expression='1';refused('changed shoulder cone driver refused',lambda:arm.validate(rig,profile));rig.animation_data.drivers[0].driver.expression=oldexpression;refresh()
pb.scale=(1.3,1.3,1.3);refresh();x=arm.observe(rig,profile);assert abs(x['upper_length_m']-baseline['upper_length_m'])<2e-6 and abs(x['lower_length_m']-baseline['lower_length_m'])<2e-6;tests.append({'name':'native control segment stretch blocked','passed':True});pb.scale=(1,1,1);reset();arm.validate(rig,profile,geometry.elbow_report(rig))
refused('unsafe forearm roll refused before writes',lambda:arm.set_request(rig,profile,{**base,'flex_deg':flex,'forearm_roll_deg':81}))
refused('nonfinite forearm roll refused before writes',lambda:arm.set_request(rig,profile,{**base,'flex_deg':flex,'forearm_roll_deg':float('nan')}))
assert all(pb[n]==base[n] for n in base) and abs(rb.rotation_euler.y-roll)<1e-6;tests.append({'name':'unsafe forearm request preserves source control state','passed':True})
w0=Vector(arm.observe(rig,profile)['wrist']);e0=Vector(arm.observe(rig,profile)['elbow']);rb.rotation_euler.y=2.;refresh();x=arm.observe(rig,profile);assert 79.99<=x['forearm_roll_deg']<=80.001;tests.append({'name':'native measured-axis pronation capped at80deg','passed':True,'observed_deg':x['forearm_roll_deg']});assert (Vector(x['wrist'])-w0).length<2e-6 and (Vector(x['elbow'])-e0).length<2e-6;tests.append({'name':'forearm axial control leaves both joint endpoints fixed','passed':True});reset()
rb.rotation_euler.x=.5;rb.rotation_euler.z=.5;refresh();x=arm.observe(rig,profile);assert max(abs(x['forearm_control_euler'][i]) for i in [0,2])<1e-5;tests.append({'name':'native nonaxial forearm control rotation blocked','passed':True});reset()
c=rb.constraints['R4 measured forearm axial turn'];c.mute=True;refused('disabled forearm guard refused',lambda:arm.validate(rig,profile));c.mute=False;refresh();oldmax=c.max_y;c.max_y+=.1;refused('expanded forearm bounds refused',lambda:arm.validate(rig,profile));c.max_y=oldmax;refresh();arm.validate(rig,profile,geometry.elbow_report(rig));style=guard_style.validate(rig,bpy.data.objects['Varangian_Core_sword_shield_Weapon'],build);tests.append({'name':'actual equipped corrected guard passes coupled style gates GREEN','passed':True,'observed':style})
result={'state':'COMPLETE_NATIVE_RED_GREEN_LIMIT_REGRESSION','failed_sha256':sha(failed),'candidate_sha256':sha(candidate),'tests':tests,'limits':['Deliberate native rig mutations and evaluated controls; no source/candidate save.','Action-specific guards, not universal clinical anatomy or author visual approval.','Mixed skin disjoint surfaces sampled; original first audit shared-triangle counts are not penetration evidence.']};(O/'regression_b.json').write_text(json.dumps(result,indent=2)+'\n');print('NATIVE_GUARD_REGRESSION',len(tests),'PASS',flush=True)
