"""One narrow omitted-down-hemisphere diagnostic; no authority or scene save."""
import bpy,json,math,sys,time
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;R34=H.parent/'dig_reset_r34'
sys.path[:0]=[str(R34/'reference'),str(H.parent/'dig_arm_push_r26')]
import guard_upper_body as g
from arm_solver import ArmSolver,wrist_decomp
import validate_cycle as c
import inspect_initial as inspection
K=json.loads(g.KEY.read_text(encoding='utf-8'));rig=bpy.data.objects[g.RIG_NAME]
guard=g.NativeGuard(rig,K)
solver=ArmSolver(rig,K,bounds={'l':{'supination':(-65,65),'extension':(-25,25),'deviation_radial':(-12,12)}})
oldcase=json.loads((R34/'case.json').read_text(encoding='utf-8'))
sourceContain=inspection.source_forearm_clearance(oldcase)
def crossed(a,b):
 return {tuple(a['faces'][i]) for i,j in a['tree'].overlap(b['tree']) if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],[b['verts'][k] for k in b['faces'][j]])=='crossing'}
sourceSkin=crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig))
scene=R34/'out/initial_pose_v4.blend';pins={p:g._sha(p) for p in (g.SOURCE,g.KEY,Path(g.__file__),g.HELPERS/'arm_solver.py',H/'fit_downward_left.py',H/'case.json',scene)}
bpy.ops.wm.open_mainfile(filepath=str(scene));rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy();solver.rig,solver.pb,solver.W=rig,pb,W
BASE={n:p.matrix_basis.copy() for n,p in pb.items()};WORLD={n:W@p.matrix for n,p in pb.items()}
tool=bpy.data.objects['B3_Shovel'].matrix_world.copy();shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];shield0=shield.matrix_world.copy()
hand0=WORLD['hand_l'].copy();rel=tool.inverted()@hand0
S=WORLD['upperarm_l'].translation;oldE=WORLD['lowerarm_l'].translation
F=Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up']);rows=[];winners=[];t0=time.monotonic()
def vv(v):return [float(x) for x in v]
def mm(M):return [vv(r) for r in M]
for turn in (-45,):
 contact=Matrix.Rotation(math.radians(turn),4,'Z')@rel
 hand=tool@contact
 f=(hand.to_3x3()@solver.axes['l'][0]).normalized()
 neutralE=hand.translation-f*solver.lengths['l'][1]
 C,r,u=solver._circle('l',S,hand.translation)
 v=Vector((0,0,-1));v-=u*v.dot(u);v.normalize();w=u.cross(v)
 oldPole=oldE-C;oldPole-=u*oldPole.dot(u);oldPole.normalize()
 v=oldPole.copy();w=u.cross(v).normalized()
 for phi in (95,100,105):
  if time.monotonic()-t0>40:break
  for n,M in BASE.items():pb[n].matrix_basis=M
  bpy.context.view_layer.update();solver.previous_applied_twist.clear()
  E=C+r*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
  wrist=wrist_decomp('l',S,E,hand.translation,hand.to_3x3(),solver.axes['l'])
  row={'orbit_from_v4_deg':turn,'axial_from_v4_m':0,'down_reference_phi_deg':phi,'E_world':vv(E),'S_world':vv(S),'hand_world':mm(hand),
    'neutral_forearm_E':vv(neutralE),'neutral_E_shoulder_distance_m':(neutralE-S).length,'upper_length_m':solver.lengths['l'][0],
    'pole_dot_current_projected_pole':(E-C).normalized().dot(oldPole),'world_elbow_down_m':oldE.z-E.z,'wrist':wrist,
    'ellipse':(wrist['extension']/25)**2+(wrist['deviation_radial']/12)**2}
  if abs(wrist['supination'])>65 or row['ellipse']>1:row['refusal']='physical_wrist_analytic';rows.append(row);continue
  try:solver.apply('l',hand,E)
  except ValueError as ex:row['refusal']='native_apply';row['failure']=str(ex);rows.append(row);continue
  audit=guard.audit(rig);row['guard']=audit
  if not audit['passed']:row['refusal']='native_guard';rows.append(row);continue
  contain=inspection.candidate_forearm_clearance(oldcase,sourceContain)
  coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True)
  arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L'],rig,'l',distal=True)
  if not all(x['faces'] for x in (coat,skin,arm)):raise ValueError('Empty actual mesh')
  faces=crossed(skin,coat);shieldpairs=c.overlap_report(arm,c.evaluated_triangles([shield.name],rig))['narrow_phase']
  row.update(new_LH_skin_faces=[list(f) for f in sorted(faces-sourceSkin)],LH_combined_cuirass=c.overlap_report(arm,coat)['narrow_phase'],
    LH_combined_shield=shieldpairs,forearm_containment=contain,
    target_hand_error=c.matrix_error(W@pb['hand_l'].matrix,hand),
    frozen_bones_world_max_error=max(c.matrix_error(W@pb[n].matrix,M)[2] for n,M in WORLD.items() if n not in ('upperarm_l','lowerarm_l','hand_l') and not n.startswith(('index','middle','pinky','ring','thumb'))),
    tool_error=c.matrix_error(bpy.data.objects['B3_Shovel'].matrix_world,tool),shield_error=c.matrix_error(shield.matrix_world,shield0))
  row['actual_geometry_pass']=not(faces-sourceSkin) and contain['passed'] and not any(shieldpairs[n] for n in ('crossing','coplanar_overlap','touching','degenerate'))
  if row['actual_geometry_pass']:
   row['full_basis']={n:mm(p.matrix_basis) for n,p in pb.items()};winners.append(row)
  rows.append(row)
for p,digest in pins.items():
 if g._sha(p)!=digest:raise ValueError('Pinned input changed '+p.name)
out=H/'out/down_oldpole_probe.json'
if out.exists():raise ValueError('Fresh report only')
out.write_text(json.dumps({'scope':'DIAGNOSTIC_NOT_ACCEPTANCE. Narrow omitted down poles only. R35 predeclared symmetric working-wrist restriction; unchanged physical NativeGuard/source/rest/fingers, protected body/RH/head/tool. No save.',
 'inputs':[g._receipt(p) for p in pins],'script':g._receipt(Path(__file__)),
 'angle_definition':'95/100/105 degrees about projected CURRENT elbow pole on new target circle, not absolute DOWN reference','elapsed_s':time.monotonic()-t0,'rows':rows,'winners':winners[:2],'scene_saved':False},indent=2)+'\n',encoding='utf-8',newline='\n')
print('DOWN_BOUNDARY_DONE',json.dumps({'report':g._receipt(out),'winners':len(winners),'rows':[{k:v for k,v in r.items() if k not in ('guard','forearm_containment','full_basis','hand_world')} for r in rows]}),flush=True)
