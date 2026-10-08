"""Actual mass/release/joint regression, separate from visual naturalness."""
import bpy,json,math,hashlib
from pathlib import Path
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r3'
d=json.loads((O/'body_physics.json').read_text());m=json.loads((O/'manifest.json').read_text())
old=json.loads((R/'art/varangian/review/sword_disease_r2/body_physics.json').read_text())
assert next(j for j in old['joints'] if j['child']=='lowerarm_l')['fixed']
assert not next(j for j in d['joints'] if j['child']=='lowerarm_l')['fixed']
p=d['mass_profile'];assert abs(sum(p['body_segment_kg'].values())-80)<1e-8
assert abs((p['body_segment_kg']['thigh_l']+p['body_segment_kg']['thigh_r'])/80-.2832)<1e-8
head=[x['matrices']['Head'][2][3] for x in d['rows'][:19]];pelvis=[x['matrices']['pelvis'][2][3] for x in d['rows'][:19]]
onset={'release_frame':d['release_frame'],'head_drop_by12_m':head[0]-head[12],'pelvis_drop_by12_m':pelvis[0]-pelvis[12],'first18_head_rise_m':max(head)-head[0]}
assert onset['release_frame']==2 and onset['head_drop_by12_m']>.3 and onset['pelvis_drop_by12_m']>.3 and onset['first18_head_rise_m']<.004,onset
bpy.ops.wm.open_mainfile(filepath=str(O/'Body_Bullet_Authoring.blend'),load_ui=False)
actual={n:bpy.data.objects['Bullet '+n].rigid_body.mass for n in p['body_segment_kg']}
assert all(abs(actual[n]-p['body_segment_kg'][n]-p['equipment_segment_kg'].get(n,0))<1e-5 for n in actual)
joint=bpy.data.objects['Joint lowerarm_l'].rigid_body_constraint;assert joint.type=='GENERIC' and joint.use_limit_ang_x
assert joint.limit_ang_x_upper-joint.limit_ang_x_lower>math.radians(100)
strap=bpy.data.objects['Joint forearm straps'].rigid_body_constraint
assert strap.type=='GENERIC' and abs(math.degrees(strap.limit_ang_x_upper)-d['shield_strap']['angular_limit_deg'])<.001 and strap.use_limit_lin_x and strap.limit_lin_x_upper==0
bpy.context.scene.frame_set(1);assert strap.disable_collisions;bpy.context.scene.frame_set(2);assert not strap.disable_collisions
assert abs(bpy.data.objects['Bullet shield'].rigid_body.friction-.35)<1e-5
e=bpy.data.objects['Joint initial grip clearance, enables collision2'];bpy.context.scene.frame_set(1);assert e.rigid_body_constraint.disable_collisions;bpy.context.scene.frame_set(2);assert not e.rigid_body_constraint.disable_collisions
w=json.loads((O/'sword_physics.json').read_text());f=w['release_frame'];a=w['rows'][f-1]['matrix'];b=w['rows'][f]['matrix'];jump=math.hypot(b[0][3]-a[0][3],b[1][3]-a[1][3]);assert jump<.03,jump
record={'candidate_sha256':m['candidate_sha256'],'all_passed':True,'baseline':'R2 fixed shield elbow and manual mass distribution RED','physical_onset':onset,'mass_profile':p,'reopened_segment_masses':actual,'shield_elbow':'GENERIC native hinge; dynamic','sword_release_xy_jump_m':jump,'limits':'Mass, COM provenance, loss of support and native joint setup only. Does not certify final shield attitude, naturalness or clinical anatomy; actual saved geometry and complete production render reviewed separately.'}
(O/'onset_checks.json').write_text(json.dumps(record,indent=2));print('MASS_ONSET_PASS',onset,flush=True)
