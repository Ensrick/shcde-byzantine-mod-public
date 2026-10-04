"""Fresh-open full phase bank, anatomical complaint and protected geometry audit."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def geometry():
 out={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  payload={'vertices':[list(v.co) for v in o.data.vertices],'polygons':[list(p.vertices) for p in o.data.polygons],'uv':[[list(v.uv) for v in layer.data] for layer in o.data.uv_layers],'weights':[[[o.vertex_groups[g.group].name,g.weight] for g in v.groups] for v in o.data.vertices]}
  out[o.name]=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
 return out
candidate=Path(bpy.data.filepath);candidatehash=sha(candidate);source=REPO/'art/hoplite/shield_icon_candidate/star_pattern_round2/scalloped_star/hoplite_scalloped_star.blend';beforehash=sha(source)
bpy.ops.wm.open_mainfile(filepath=str(source));before=geometry();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rests={n:[list(r) for r in b.matrix_local] for n,b in rig.data.bones.items()};oldactions={a.name:len(a.fcurves) for a in bpy.data.actions}
bpy.ops.wm.open_mainfile(filepath=str(candidate));after=geometry();assert all(after.get(n)==h for n,h in before.items()),'Protected source geometry/UV/weights changed'
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];assert all(max(abs(rig.data.bones[n].matrix_local[i][j]-m[i][j]) for i in range(4) for j in range(4))<1e-6 for n,m in rests.items())
assert all(bpy.data.actions.get(n) and len(bpy.data.actions[n].fcurves)==c for n,c in oldactions.items())
d=json.loads((HERE/'dig.json').read_text());bank=json.loads((REPO/'art/shared_motions/banks/dig_r1.json').read_text());act=rig.animation_data.action;assert act.name=='SharedHuman_Dig_R1_Phases';rig.animation_data.action_slot=act.slots[0]
sys.path.insert(0,str(HERE.parent));import b1_common as b1
# Sole function needs only these rig/mesh selectors, never mutate a played action.
class SoleContext:pass
ctx=SoleContext();ctx.rig=rig;ctx.feet=bpy.data.objects[b1.FEET];ctx.sole_side={'l':[v.co.x>.015 for v in ctx.feet.data.vertices],'r':[v.co.x<-.015 for v in ctx.feet.data.vertices]}
import numpy as np
ctx.sole_side={s:np.array(v) for s,v in ctx.sole_side.items()}
rows=[];pose_err=[];attachment_err=[];props_err=[];positions=[];forward=Vector((0,-1,0))
for i,f in enumerate(bank['phase_bank']['frames']):
 bpy.context.scene.frame_set(int(f));bpy.context.view_layer.update();mw=rig.matrix_world
 for n in bank['body_bones']:
  expected=Matrix(bank['evaluated_armature_matrices'][i][n]);pose_err.append(max(abs(rig.pose.bones[n].matrix[r][c]-expected[r][c]) for r in range(4) for c in range(4)))
 hip,knee,ankle=[mw@rig.pose.bones[n+'_l'].head for n in ('thigh','calf','foot')];axis=(ankle-hip).normalized();v=knee-hip-axis*(knee-hip).dot(axis)
 chest=mw@rig.pose.bones['spine_03'].matrix;shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];local=chest.inverted()@shield.matrix_world;expected=Matrix(d['meta']['shared_attachment']['shield']['local_matrix_rows'])
 attachment_err.append(max(abs(local[r][c]-expected[r][c]) for r in range(4) for c in range(4)))
 for n,matrices in d['meta']['objects_armature_space_4x4_row_major'].items():
  e=Matrix([matrices[i][j:j+4] for j in range(0,16,4)]);actual=mw.inverted()@bpy.data.objects[n].matrix_world;props_err.append(max(abs(actual[r][c]-e[r][c]) for r in range(4) for c in range(4)))
 for n,flags in d['meta']['visible'].items():assert bpy.data.objects[n].hide_render==(not flags[i])
 rows.append({'phase':f,'left_forward_mm':v.dot(forward)*1000,'left_sole_mm':b1.sole_min(ctx,'l')*1000,'right_sole_mm':b1.sole_min(ctx,'r')*1000});positions.append([list(mw@rig.pose.bones[n].head) for n in bank['body_bones']])
assert max(pose_err)<2e-6 and max(attachment_err)<5e-6 and max(props_err)<5e-6
assert min(r['left_forward_mm'] for r in rows)>20
assert min(min(r['left_sole_mm'],r['right_sole_mm']) for r in rows)>-4
baseline=json.loads((HERE/'baseline_probe.json').read_text());assert max(r['legs']['l']['bend_forward_m'] for r in baseline['rows'])<0,'Known rejected baseline must fail forward-knee test'
steps=[float(np.linalg.norm(np.array(positions[(i+1)%15])-np.array(positions[i]),axis=1).max())*1000 for i in range(15)]
report={'status':'PASS scoped fresh-open checks; author review pending','candidate':str(candidate),'candidate_sha256':candidatehash,'source_scene':str(source),'source_sha256':beforehash,'source_motion_sha256':sha(HERE.parent/'b4_dig/dig.json'),'samples':15,'body_matrix_samples':len(pose_err),'prop_matrix_samples':len(props_err),'protected_meshes':len(before),'protected_rest_bones':len(rests),'source_actions_retained':len(oldactions),'pose_matrix_error_max':max(pose_err),'prop_matrix_error_max':max(props_err),'shield_fixed_local_matrix_error_max':max(attachment_err),'left_knee_forward_mm_min':min(r['left_forward_mm'] for r in rows),'baseline_rejected_by_knee_test':True,'rows':rows,'whole_body_step_mm_including_wrap':steps,'limitations':['Native phase bank uses held poses; interphase interpolation is not the installed playback.','Collision coverage: build checked shield/body, helmet and shovel triangle pairs at all15 native poses. Continuous collisions and every possible target outfit are untested.','No anatomical certification or live gameplay test; author visual review pending.']}
assert sha(source)==beforehash and sha(candidate)==candidatehash
(HERE/'saved_checks.json').write_text(json.dumps(report,indent=2)+'\n');print('SAVED_DIG_CHECKS',json.dumps({k:v for k,v in report.items() if k not in ('rows','whole_body_step_mm_including_wrap','limitations')}),flush=True)
