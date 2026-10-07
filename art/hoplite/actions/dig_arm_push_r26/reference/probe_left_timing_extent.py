"""Read-only C left-clavicle timing offsets at two trouble frames only."""
import bpy,json,sys,math,time,hashlib,itertools
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=HERE.parents[4]
sys.path.insert(0,str(ACTION));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
import build_cycle as d
import validate_cycle as checks
from contact_path import contact_matrix
recipe_path=ACTION/'out/cycle_c.json';d.P=json.loads(recipe_path.read_text());prior_path=ACTION/'out/probe_left_motion_c.json';prior_rows=json.loads(prior_path.read_text())
candidate=Path(bpy.data.filepath).resolve();expected='e78567b545092f81ddd6a30ced3dc8f73743f98218b0eea5bd625a5266da1b74'
if hashlib.sha256(candidate.read_bytes()).hexdigest()!=expected:raise ValueError('Probe must load immutable C candidate')
W,pb,solver=d.W,d.pb,d.solver;fps=scene.render.fps/scene.render.fps_base
ALLOW={8,202,203};started=time.monotonic();rows=[];clear=[]
def skin_triangle_ids():
 o=bpy.data.objects['Male_Peasant_Arms'];eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
 try:
  me.calc_loop_triangles();world=[eo.matrix_world@v.co for v in me.vertices];S=(W@pb['upperarm_l'].matrix).translation;E=(W@pb['lowerarm_l'].matrix).translation;axis=(E-S).normalized();length=(E-S).length
  groups={g.name:g.index for g in o.vertex_groups};ids={groups[n] for n in ('upperarm_l','lowerarm_l','hand_l')};lower={groups[n] for n in ('lowerarm_l','hand_l')};keep=set()
  for v,co in zip(me.vertices,world):
   a=sum(g.weight for g in v.groups if g.group in ids);lo=sum(g.weight for g in v.groups if g.group in lower)
   if a>.8 and (lo>.35 or (co-S).dot(axis)>length*.65):keep.add(v.index)
  return [{'id':tri.index,'vertices':list(tri.vertices)} for tri in me.loop_triangles if all(i in keep for i in tri.vertices)]
 finally:eo.to_mesh_clear()
def crossings(arm,other,meta):
 ids=set();pairs=0
 for ia,ib in arm['tree'].overlap(other['tree']):
  a=[arm['verts'][i] for i in arm['faces'][ia]];b=[other['verts'][i] for i in other['faces'][ib]]
  if checks.triangle_pair_kind(a,b)=='crossing':ids.add(meta[ia]['id']);pairs+=1
 return {'crossing_pairs':pairs,'skin_loop_triangle_ids':sorted(ids),'new_skin_loop_triangle_ids':sorted(ids-ALLOW)}
for frame in list(range(8,16))+list(range(86,91)):
 t=(frame-scene.frame_start)/fps;p=d.sample(t);basepro=p['shoulder_l'];basedep=p['shoulder_drop_l'];prev=prior_rows[frame-2]['arms']['l']
 for dp,dd in ([(0,-2)] if frame<=15 else [(-2,-2)]):
  if time.monotonic()-started>43:break
  pro=max(0,basepro+dp);dep=max(0,basedep+dd)
  if not(0<=pro<=30 and 0<=dep<=25):continue
  scene.frame_set(frame);bpy.context.view_layer.update();T=d.shovel.matrix_world.copy();right_before=W@pb['hand_r'].matrix;body_before={n:pb[n].matrix_basis.copy() for n in ('pelvis','spine_01','spine_02','spine_03')}
  # Recreate only the left clavicle from its source local basis, then refit
  # only the left arm to the exact saved shovel/contact target.
  for n in ('clavicle_l','upperarm_l','lowerarm_l','hand_l'):pb[n].matrix_basis=d.BASE[n]
  bpy.context.view_layer.update();turn=-20+p['turn'];axis=Vector((-math.sin(math.radians(turn)),math.cos(math.radians(turn)),0))
  d.world_rot('clavicle_l',axis,dep);d.world_rot('clavicle_l',Vector((0,0,1)),-pro)
  current=W@pb['upperarm_l'].matrix;guide=current@d.base_up['l'].inverted()@d.base_E['l'];Mh=T@contact_matrix(d.G['l'],'l',p['slide_l'])
  recovery=max(0,min(1,(t-(d.P['duration']-.45))/.45));solver.guide_weight=1+199*(recovery*recovery*(3-2*recovery));solver.clearance=d.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075};solver.previous_applied_twist={}
  row={'frame':frame,'t':t,'source_C_left_pro':basepro,'source_C_left_dep':basedep,'delta_pro':dp,'delta_dep':dd,'left_pro':pro,'left_dep':dep}
  try:
   E,arm=solver.solve('l',Mh,guide,previous=prev);solver.apply('l',Mh,E);bpy.context.view_layer.update()
   skin=checks.evaluated_triangles(['Male_Peasant_Arms'],d.rig,'l',distal=True);meta=skin_triangle_ids();torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig)
   row['skin_cuirass']=crossings(skin,torso,meta);row['skin_shield']=crossings(skin,shield,meta);row['arm']=arm
   sleeve=checks.evaluated_triangles(['Byzantine_Padded_Sleeve_L'],d.rig,'l',distal=True)
   row['sleeve_cuirass']=checks.overlap_report(sleeve,torso)['narrow_phase'];row['sleeve_shield']=checks.overlap_report(sleeve,shield)['narrow_phase']
   row['left_full_contact_error']=checks.matrix_error(W@pb['hand_l'].matrix,Mh);row['right_full_matrix_change']=checks.matrix_error(W@pb['hand_r'].matrix,right_before)
   row['body_basis_max_change']=max(abs(pb[n].matrix_basis[i][j]-body_before[n][i][j]) for n in body_before for i in range(4) for j in range(4))
   row['skin_gate_clear']=not row['skin_cuirass']['new_skin_loop_triangle_ids'] and not row['skin_shield']['skin_loop_triangle_ids']
   if row['skin_gate_clear']:clear.append({k:row[k] for k in ('frame','delta_pro','delta_dep','left_pro','left_dep','skin_cuirass','skin_shield')});print('LEFT_SHOULDER_CLEAR',json.dumps(clear[-1]),flush=True)
  except Exception as ex:row['fit_error']=str(ex)
  rows.append(row)
 if time.monotonic()-started>43:break
out={'scope':'Read-only isolated C trouble-frame left-clavicle timing offsets. Exact torso, shovel, authored left axial slide, complete hand orientations/right contact and source limits unchanged. Refit uses frozen C previous diagnostic row. Clear local skin gate is not connected-motion approval.',
 'candidate':candidate.relative_to(REPO).as_posix(),'candidate_sha256':expected,'frozen_recipe':recipe_path.relative_to(REPO).as_posix(),'recipe_sha256':hashlib.sha256(recipe_path.read_bytes()).hexdigest(),'previous_rows':prior_path.relative_to(REPO).as_posix(),'previous_rows_sha256':hashlib.sha256(prior_path.read_bytes()).hexdigest(),
 'seconds':time.monotonic()-started,'baseline_allowed_skin_loop_triangle_ids':sorted(ALLOW),'tested':len(rows),'clear_targets':clear,'trials':rows}
(HERE/'probe_left_timing_extent.json').write_text(json.dumps(out,indent=2));print('LEFT_SHOULDER_PROBE_DONE',len(rows),len(clear),time.monotonic()-started,flush=True)
