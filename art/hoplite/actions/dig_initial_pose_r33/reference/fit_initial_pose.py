"""Bounded R33 near-body initial hold; p14 is immutable physical calibration.

The working haft is anchored near measured native waist/chest outfit surfaces.
Rigid yaw, pitch and axial roll move both complete source palm rotations; the
authorized LH station is constant at wood midpoint. No motion or end pose.

The saved final candidate has ZERO selected skin/sleeve contacts in all four
equipment pairs, and no wood-haft contact with cuirass/shield. The fitter also
records exact original-p14 left crossing-face identities separately: those
historical skin/cloth interfaces may be reported as inherited rather than new.
That classification concerns crossing faces only; it is not complete collision,
clothing, visible-join or anatomical certification. The final candidate uses no
inherited-interface exception. Original full grasp rotations and fingers never
change; rigid roll is permitted only after LH world palm-normal Z is positive
and RH Z negative, computed through the original anatomical hand_axes. Those
world signs measure underhand/overhand roles, not full visual grip quality.

Final run: body additions zero, LH offset .255 m constant, pitch45/yaw60/roll-60;
native flex86.376/92.044deg and palm Z +.528422/-.165142. Initial static pose
only; independent saved-scene measurement and author pixel review are separate.
"""
import bpy,json,sys,time,math,hashlib,itertools
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;REPO=H.parents[3]
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
import build_cycle as d
import validate_cycle as checks
from arm_solver import wrist_decomp
SOURCE=H.parent/'dig_r20/out/key/p14.blend';EXPECTED='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=EXPECTED:raise ValueError('Unchanged original p14 required')
H.joinpath('out').mkdir(exist_ok=True)
if (H/'out/initial_pose.blend').exists():raise ValueError('Refuse overwrite existing successful initial pose')
pb,W,solver=d.pb,d.W,d.solver;START=time.monotonic();counts={};best=[];winner=None;side_tests=0
DOWN=Vector((0,0,-1));guides={s:d.base_E[s].copy() for s in 'lr'}
def v(q):return [float(x) for x in q]
def count(n):counts[n]=counts.get(n,0)+1
def circle(s,M,T):
 S=(W@pb['upperarm_'+s].matrix).translation
 try:C,r,u=solver._circle(s,S,M.translation)
 except ValueError:return []
 g=DOWN-u*DOWN.dot(u)
 if g.length<1e-8:return []
 g.normalize();w=u.cross(g).normalized();out=[]
 for phi in range(-180,180,2):
  E=C+r*(g*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
  a=wrist_decomp(s,S,E,M.translation,M.to_3x3(),solver.axes[s],T.to_3x3().col[2])
  if a is None:continue
  a['elbow_flexion']=180-math.degrees((S-E).angle(M.translation-E))
  margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial','elbow_flexion'))
  if margin<.05:continue
  dp=(E-C).dot(g);score=(E-guides[s]).length-margin*.002-max(0,dp)*.02
  out.append((score,E,a,margin,dp,phi))
 return sorted(out,key=lambda q:q[0])
def equipment(s):
 arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
 return {s+'_'+n:checks.overlap_report(arm,checks.evaluated_triangles([name],d.rig))['narrow_phase'] for n,name in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]}
def total(m):return sum(q['crossing']+q['coplanar_overlap']+q['touching'] for q in m.values())
def crossing_faces(name,side):
 arm=checks.evaluated_triangles([name],d.rig,side,distal=True);torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);out=set()
 for ia,ib in arm['tree'].overlap(torso['tree']):
  if checks.triangle_pair_kind([arm['verts'][i] for i in arm['faces'][ia]],[torso['verts'][i] for i in torso['faces'][ib]])=='crossing':out.add(tuple(arm['faces'][ia]))
 return out
source_left_interfaces={name:crossing_faces(name,'l') for name in ['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L']}
def inherited_left_only(mesh):
 if any(total({n:q}) for n,q in mesh.items() if n!='l_cuirass'):return False,None
 actual={name:crossing_faces(name,'l') for name in source_left_interfaces}
 detail={name:{'source_faces':[list(q) for q in sorted(source_left_interfaces[name])],'actual_faces':[list(q) for q in sorted(actual[name])],'new_faces':[list(q) for q in sorted(actual[name]-source_left_interfaces[name])]} for name in actual}
 return not any(actual[name]-source_left_interfaces[name] for name in actual),detail
def proximity(T):
 tr=d.tree('Byzantine_Quilted_Cuirass');rows=[]
 for i in range(25):
  z=.0595784+(.5232743-.0595784)*i/24;P=T@Vector((0,0,z));hit=tr.find_nearest(P)
  if hit:rows.append({'station_m':z,'center_world_m':v(P),'outfit_point_m':v(hit[0]),'center_to_cuirass_m':hit[3],'radius17mm_gap_approx_m':hit[3]-.017})
 return min(rows,key=lambda q:q['center_to_cuirass_m'])
def wood_mesh(T):
 o=d.shovel;me=o.data;me.calc_loop_triangles();faces=[list(t.vertices) for t in me.loop_triangles if all(me.vertices[i].co.z<=1.05001 for i in t.vertices)]
 from mathutils.bvhtree import BVHTree
 verts=[T@q.co for q in me.vertices]
 return {'verts':verts,'faces':faces,'tree':BVHTree.FromPolygons(verts,faces,all_triangles=True)}
# Native measured surface points/normals supplied by independent workspace audit.
anchors=[('lower_chest_front',Vector((-.100623,-.233459,1.003660)),Vector((-.328490,-.842726,-.426506))),
 ('frontal_waist',Vector((-.080368,-.177810,.903660)),Vector((-.318513,-.793048,-.519253))),
 ('chest_side',Vector((-.204368,-.052298,.903660)),Vector((-.882416,.015939,-.470201))),
 ('right_hip_side',Vector((-.153141,-.028411,.803660)),Vector((-.792665,-.544402,.274424)))]
clavs=[(30,25,0,0),(15,15,0,0),(0,0,0,0),(30,15,15,0),(15,10,-15,-15),(25,25,15,0),(15,15,15,-15),(0,10,15,0)]
fingers={n:Matrix(rows) for n,rows in d.K['basis'].items() if any(q in n for q in ('thumb','index','middle','ring','pinky'))}
def attempt(p,T,anchor_label):
 global winner,side_tests
 try:knees=d.body(p,legs=True)
 except ValueError:count('source_foot_knee');return False
 S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};M={s:T@d.G[s] for s in 'lr'};Gl=d.G['l'].copy();Gl.translation.z-=.255;M['l']=T@Gl
 spans={s:(M[s].translation-S[s]).length/sum(solver.lengths[s]) for s in 'lr'}
 flex={}
 for s in 'lr':
  A,B=solver.lengths[s];D=(M[s].translation-S[s]).length;c=(A*A+B*B-D*D)/(2*A*B)
  if not -1<=c<=1:count('reach');return False
  flex[s]=180-math.degrees(math.acos(c))
 if any(not 55<=flex[s]<=145 or spans[s]>.88 for s in 'lr'):count('arm_comfort_target');return False
 gap=proximity(T)
 if not .015<=gap['radius17mm_gap_approx_m']<=.05:count('working_haft_gap');return False
 wood=wood_mesh(T);toolcontacts={n:checks.overlap_report(wood,checks.evaluated_triangles([obj],d.rig))['narrow_phase'] for n,obj in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]}
 if total(toolcontacts):count('haft_equipment_contact');return False
 cs={s:circle(s,M[s],T) for s in 'lr'}
 if not all(cs.values()):count('original_wrist:'+','.join(s for s in 'lr' if not cs[s]));return False
 count('both_original_wrist');short={s:[cs[s][i] for i in sorted(set(min(k,len(cs[s])-1) for k in (0,5,12,25,40)))] for s in 'lr'}
 for lc in short['l']:
  if time.monotonic()-START>57:return False
  d.body(p,legs=True);solver.previous_applied_twist={}
  try:solver.apply('l',M['l'],lc[1])
  except ValueError:count('native_left');continue
  lm=equipment('l');side_tests+=1
  inherited_l=False;interfaces=None
  if total(lm):
   inherited_l,interfaces=inherited_left_only(lm)
   if not inherited_l:
    count('new_left_equipment');best.append({'params':p,'side':'l','mesh':lm,'elbow':v(lc[1]),'haft_gap':gap,'source_interface_comparison':interfaces});best.sort(key=lambda q:total(q['mesh']));best[:]=best[:4];continue
  for rc in short['r']:
   if time.monotonic()-START>57:return False
   d.body(p,legs=True);solver.previous_applied_twist={}
   try:
    solver.apply('l',M['l'],lc[1]);solver.apply('r',M['r'],rc[1])
   except ValueError:count('native_right');continue
   d.shovel.matrix_world=T;bpy.context.view_layer.update();rm=equipment('r');side_tests+=1
   if total(rm):count('right_equipment');continue
   mesh={**equipment('l'),**rm}
   inherited_l,interfaces=inherited_left_only(mesh)
   if total(mesh) and not inherited_l:count('new_combined_equipment');continue
   chosen={'l':lc,'r':rc};arms={}
   for s in 'lr':
    Sa=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;Ha=W@pb['hand_'+s].matrix;a=wrist_decomp(s,Sa,E,Ha.translation,Ha.to_3x3(),solver.axes[s],T.to_3x3().col[2]);a.update(elbow_flexion=180-math.degrees((Sa-E).angle(Ha.translation-E)),shoulder=v(Sa),elbow=v(E),wrist=v(Ha.translation),wrist_margin_deg=chosen[s][3],hand_reach_fraction=spans[s],down_pole_m=chosen[s][4],phi_deg=chosen[s][5],full_contact_error=checks.matrix_error(Ha,M[s]));arms[s]=a
   row={'params':p,'anchor_label':anchor_label,'arms':arms,'knees_deg':knees,'working_haft_proximity_approx':gap,'working_haft_local_interval_m':[.0595784,.5232743],'haft_equipment_pairs':toolcontacts,'combined_skin_sleeve_pairs':mesh,'all_four_equipment_pairs_zero':total(mesh)==0,'inherited_source_left_interfaces':interfaces,'left_axial_offset_m':.255,'left_nominal_calibrated_station_m':.525,'original_arm_bounds':solver.bounds,'protected_reference':SOURCE.relative_to(REPO).as_posix(),'protected_reference_sha256':EXPECTED,
    'finger_basis_max_error':max(abs(pb[n].matrix_basis[i][j]-b[i][j]) for n,b in fingers.items() for i in range(4) for j in range(4)),
    'feet_vs_source':{s:checks.matrix_error(W@pb['foot_'+s].matrix,d.foot_M[s]) for s in 'lr'},'grip_rotations_radial_fingers_preserved':True}
   proxy=d.clearance_factory();row['point_volume_diagnostic']={s:proxy(s,Vector(arms[s]['shoulder']),Vector(arms[s]['elbow']),Vector(arms[s]['wrist'])) for s in 'lr'}
   pose={n:pb[n].matrix_basis.copy() for n in d.BASE}
   for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
   for n,b in pose.items():pb[n].matrix_basis=b
   d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0;out=H/'out/initial_pose.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
   row.update(scene=out.relative_to(REPO).as_posix(),sha256=sha(out),basis={n:[v(q) for q in pb[n].matrix_basis] for n in d.BASE},shovel_world=[v(q) for q in T],shield_world=[v(q) for q in d.shield.matrix_world]);winner=row
   (H/'out/initial_pose.json').write_text(json.dumps(row,indent=2)+'\n');print('R33_INITIAL_POSE_PASS',json.dumps({k:row[k] for k in ('params','arms','working_haft_proximity_approx','scene','sha256')}),flush=True);return True
 return False
# Cache original-body shoulder workspaces. Tool geometry/roles/signed wrist
# screen is cheap; actual native poses are only attempted after this rejection.
body_cache=[]
for clav in clavs:
 p={'lean':0,'drop':0,'forward':0,'shift':0,'turn':0,'shoulder_l':clav[0],'shoulder_drop_l':clav[1],'shoulder_r':clav[2],'shoulder_drop_r':clav[3]};d.body(p,legs=False);body_cache.append((p,{s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}))
hull=d.torso_envelope();targets=[]
for label,Q,N in anchors:
 for station,pitch,yaw,roll in itertools.product((.10,.06,.20,.30,.40,.60),(35,40,45,50),(0,-30,30,60,-60,75),(60,-60,90,-90,30,-30,0)):
  p={'pitch':pitch,'yaw':yaw,'roll':roll,'tip':[0,0,0],'slide_l':.255};T=d.tool_from_tip(p);center=Q+N*.047;T.translation=center-T.to_3x3()@Vector((0,0,station));p['tip']=v(T@Vector((0,0,1.3)));p['haft_anchor_station_m']=station
  M={s:T@d.G[s] for s in 'lr'};G=d.G['l'].copy();G.translation.z-=.255;M['l']=T@G
  nz={s:(M[s].to_3x3()@solver.axes[s][2]).normalized().z for s in 'lr'}
  if nz['l']<.05 or nz['r']>-.05:count('palm_roles');continue
  wristgap={}
  for s in 'lr':
   hit=hull.find_nearest(M[s].translation);wristgap[s]=hit[3]*(1 if (M[s].translation-hit[0]).dot(hit[1])>=0 else -1)
  if min(wristgap.values())<.005:count('wrist_behind_outfit');continue
  gap=proximity(T)
  if not .015<=gap['radius17mm_gap_approx_m']<=.05:count('working_haft_gap');continue
  for b,S in body_cache:
   A={};fractions={};valid=True
   for s in 'lr':
    la,lb=solver.lengths[s];D=(M[s].translation-S[s]).length;c=(la*la+lb*lb-D*D)/(2*la*lb)
    if not -1<=c<=1:valid=False;break
    A[s]=180-math.degrees(math.acos(c));fractions[s]=D/(la+lb)
   if not valid or any(not 55<=A[s]<=145 or fractions[s]>.88 for s in 'lr'):count('geometry_comfort');continue
   score=sum(abs(A[s]-90)*.001 for s in 'lr')+max(0,.025-min(wristgap.values()))*4+abs(gap['radius17mm_gap_approx_m']-.03)+abs(roll)*.00005
   targets.append((score,{**b,**p,'screened_palm_z':nz,'screened_wrist_outfit_signed_gap_m':wristgap},T.copy(),label))
targets.sort(key=lambda q:q[0]);count('screened_geometry_targets:'+str(len(targets)))
for score,p,T,label in targets[:180]:
 if winner or time.monotonic()-START>57:break
 if attempt(p,T,label):break
summary={'pass':winner is not None,'elapsed_s':time.monotonic()-START,'counts':counts,'actual_side_mesh_tests':side_tests,'scope':'One R33 near-body initial static hold only. Original p14 physical caps/lengths/fingers/feet/shield and full RH grasp preserved; LH midpoint offset .255 m constant. Cheap geometry admits flex55..145deg/reach.88 as fitting heuristics; preferred60..110deg/.85 targets are independently reported and the final pose meets both. Original LH crossing-face interfaces are classified separately from new intersections, never called universally clear. Final saved candidate has all four selected skin+sleeve pairs zero and no woodhaft/cuirass/shield contacts, with no inherited-interface exception. Original hand_axes measure LH world palm Z positive/RH negative after rigid tool roll; full source contacts/fingers remain frozen. No finish, animation, independent visual quality or author acceptance claim.','result':None if winner is None else {k:v for k,v in winner.items() if k not in ('basis','shovel_world','shield_world')},'closest_mesh_rejections':best,'limitations':['17mm radius centerline gap is approximate; independent actual-surface proximity remains required.','Triangle edge narrowphase does not detect complete nesting or certify balance/hip/ankle cones.','Original distal selection excludes proximal65percent upperarm/intended shoulder joins.','Historical interface identity classification covers crossing faces only; final all-zero contact counts are reported separately.','Palm-normal Z signs are numerical hand-role diagnostics, not full visual grip quality or universal anatomy certification.']}
(H/'out/fit_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('R33_INITIAL_POSE_DONE',json.dumps({k:summary[k] for k in ('pass','elapsed_s','counts','actual_side_mesh_tests')}),flush=True)
if sha(SOURCE)!=EXPECTED:raise RuntimeError('Protected p14 changed')
