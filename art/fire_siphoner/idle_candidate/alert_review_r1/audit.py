"""Freshly sample the existing alert on the cleaned current model; no save."""
import bpy, sys, json, hashlib, ast, math
import numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent; UNIT=HERE.parent.parent; ART=UNIT.parent
SOURCE=HERE.parent/'inspection_r1/fire_siphoner_weapon_inspection_r1.blend'
EXPECTED='d58ef56f4eb9e9987cbab7a957690706a298e1986794433a1ae28a5ac0353732'
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)==EXPECTED and Path(bpy.data.filepath).resolve()==SOURCE.resolve()
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT/'aim_candidate')]
import anim_cookbook as ac, gear_kit as gk, b1_common as b1, closer_carry_common as cc, elbow_coverage_r24 as ec
nodes=ast.parse((UNIT/'carry_candidate/audit_r2.py').read_text()).body
exec(compile(ast.Module(body=[n for n in nodes if isinstance(n,ast.FunctionDef) and n.name in ('material','capture')],type_ignores=[]),'<fingerprints>','exec'))
pair=('FS_Alert_Idle_R1','FS_Alert_Idle_R1_Prop')
original=HERE.parent/'r1/fire_siphoner_idles_r1.blend'
assert sha(original)=='725e08da67f562e730ff355bda119400cb63a5645080dee132db68be07b5d6e4'
bpy.ops.wm.open_mainfile(filepath=str(original)); old=capture()[1]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE)); current=capture(); assert all(old[n]==current[1][n] for n in pair)
scene=bpy.context.scene; rig=bpy.data.objects[b1.RIG]; prop=bpy.data.objects['Sol_Hand_Siphon']; ctx=b1.Ctx()
ac.play(rig,bpy.data.actions['FS_Closer_Chest_Carry_R10']); scene.frame_set(1)
fingers={n:rig.pose.bones[n].matrix_basis.copy() for n in b1.FINGERS}
scales={n:tuple(p.scale) for n,p in rig.pose.bones.items()}
cc.GRIPS['l']-=Vector((0,0,.27))
head=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and (o.parent_bone=='Head' or any(s in o.name.lower() for s in ('head','helm','beard','eyes','hair')))]; assert head
ac.play(rig,bpy.data.actions[pair[0]]); ac.play(prop,bpy.data.actions[pair[1]])
rows=[]; ints=[]; feet={s:[] for s in 'lr'}; first=None
for i in range(321):
 t=1+i*.25; scene.frame_set(int(t),subframe=t%1); bpy.context.view_layer.update()
 assert all(gk.matrix_error(rig.pose.bones[n].matrix_basis,m)<1e-5 for n,m in fingers.items())
 assert all(max(abs(v-w) for v,w in zip(rig.pose.bones[n].scale,s))<1e-6 for n,s in scales.items())
 grips=cc.measurements(rig,prop); hits=ec.contacts(cc,prop); trees=gk.FrameTrees(); hh={o.name:trees.overlap(prop,o) for o in head}
 soles={s:(b1.sole_min(ctx,s)-b1.GROUND_Z)*1000 for s in 'lr'}
 assert max(g['grip_error_mm'] for g in grips.values())<.01 and not any(hits.values()) and not any(hh.values()),(t,grips,hits,hh)
 assert min(soles.values())>=0
 for s in 'lr': feet[s].append(rig.matrix_world@rig.pose.bones['foot_'+s].head)
 pose={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
 if i==0: first=pose
 if i==320: last=pose
 if t.is_integer(): ints.append(b1.capture(rig))
 rows.append({'frame':t,'grip_error_mm':max(g['grip_error_mm'] for g in grips.values()),'forearm_knuckle_angle_deg':max(g['wrist_knuckle_axis_deg'] for g in grips.values()),'sole_clearance_mm':min(soles.values()),'muzzle_elevation_deg':math.degrees(math.asin(prop.matrix_world.to_3x3().col[2].normalized().z))})
seam=max(gk.matrix_error(first[n],last[n]) for n in first); assert seam<1e-6
steps=sorted([(math.degrees(a[n][0].rotation_difference(b[n][0]).angle),n,i+1,i+2) for i,(a,b) in enumerate(zip(ints[:-1],ints[1:])) for n in b1.BODY],reverse=True); assert steps[0][0]<2
assert sha(SOURCE)==EXPECTED
report={'source':str(SOURCE),'source_sha256':EXPECTED,'actions':pair,'original_alert_action_fingerprints_unchanged':True,'samples':len(rows),'original_fingers_and_scales_preserved':True,'current_meshes':len(current[0]),'current_actions':len(current[1]),'grip_max_error_mm':max(x['grip_error_mm'] for x in rows),'forearm_knuckle_max_deg':max(x['forearm_knuckle_angle_deg'] for x in rows),'tested_prop_body_and_head_contacts':0,'contact_head_objects':[o.name for o in head],'min_sole_clearance_mm':min(x['sole_clearance_mm'] for x in rows),'seam':seam,'largest_integer_joint_steps':steps[:5],'ankle_xy_drift_mm':max((p.xy-ps[0].xy).length*1000 for ps in feet.values() for p in ps),'limits':['Sampled intersections, not continuous proof or complete garment self-contact.','Forearm-to-knuckle is diagnostic, not a complete anatomical wrist measurement.','Four-second preview only; plume rigid; author review pending; no export/install.']}
(HERE/'fresh_audit.json').write_text(json.dumps({'report':report,'samples':rows},indent=2))
print('CURRENT ALERT AUDIT',json.dumps(report),flush=True)
