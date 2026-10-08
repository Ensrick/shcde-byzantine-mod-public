"""Bounded R33 near-body initial hold; p14 is immutable physical calibration.

The working haft is anchored near measured native waist/chest outfit surfaces.
Rigid yaw, pitch and axial roll move both complete source palm rotations; the
authorized LH station is constant at wood midpoint. No motion or end pose.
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
 ('chest_side',Vector((-.204368,-.052298,.903660)),Vector((-.882416,.015939,-.470201)))]
clavs=[(0,0,0,0),(15,10,0,0),(15,15,0,0),(30,25,0,0),(15,15,15,0),(0,10,15,0),(25,15,15,-10),(25,25,15,0)]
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
 if any(not 60<=flex[s]<=110 or spans[s]>.85 for s in 'lr'):count('arm_comfort_target');return False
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
  if total(lm):
   count('left_equipment');best.append({'params':p,'side':'l','mesh':lm,'elbow':v(lc[1]),'haft_gap':gap});best.sort(key=lambda q:total(q['mesh']));best[:]=best[:4];continue
  for rc in short['r']:
   if time.monotonic()-START>57:return False
   d.body(p,legs=True);solver.previous_applied_twist={}
   try:
    solver.apply('l',M['l'],lc[1]);solver.apply('r',M['r'],rc[1])
   except ValueError:count('native_right');continue
   d.shovel.matrix_world=T;bpy.context.view_layer.update();rm=equipment('r');side_tests+=1
   if total(rm):count('right_equipment');continue
   mesh={**equipment('l'),**rm}
   if total(mesh):count('combined_equipment');continue
   chosen={'l':lc,'r':rc};arms={}
   for s in 'lr':
    Sa=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;Ha=W@pb['hand_'+s].matrix;a=wrist_decomp(s,Sa,E,Ha.translation,Ha.to_3x3(),solver.axes[s],T.to_3x3().col[2]);a.update(elbow_flexion=180-math.degrees((Sa-E).angle(Ha.translation-E)),shoulder=v(Sa),elbow=v(E),wrist=v(Ha.translation),wrist_margin_deg=chosen[s][3],hand_reach_fraction=spans[s],down_pole_m=chosen[s][4],phi_deg=chosen[s][5],full_contact_error=checks.matrix_error(Ha,M[s]));arms[s]=a
   row={'params':p,'anchor_label':anchor_label,'arms':arms,'knees_deg':knees,'working_haft_proximity_approx':gap,'working_haft_local_interval_m':[.0595784,.5232743],'haft_equipment_pairs':toolcontacts,'combined_skin_sleeve_pairs':mesh,'left_axial_offset_m':.255,'left_nominal_calibrated_station_m':.525,'original_arm_bounds':solver.bounds,'protected_reference':SOURCE.relative_to(REPO).as_posix(),'protected_reference_sha256':EXPECTED,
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
# Start with body anchored/lateral shaft, not the failed R31 tool translation.
for label,Q,N in anchors:
 if winner or time.monotonic()-START>57:break
 for station,pitch,yaw,roll,clav in itertools.product((.30,.35,.25,.40),(47.010161,45,40,50,35),(60,45,30,75,15),(0,-10,10,-20,20),clavs):
  if winner or time.monotonic()-START>57:break
  p={'lean':0,'drop':0,'forward':0,'shift':0,'turn':0,'shoulder_l':clav[0],'shoulder_drop_l':clav[1],'shoulder_r':clav[2],'shoulder_drop_r':clav[3],'pitch':pitch,'yaw':yaw,'roll':roll,'tip':[0,0,0],'slide_l':.255}
  T=d.tool_from_tip(p);center=Q+N*.047;T.translation=center-T.to_3x3()@Vector((0,0,station));p['tip']=v(T@Vector((0,0,1.3)));p['haft_anchor_station_m']=station
  if attempt(p,T,label):break
summary={'pass':winner is not None,'elapsed_s':time.monotonic()-START,'counts':counts,'actual_side_mesh_tests':side_tests,'scope':'One R33 near-body initial static hold. Original p14 caps/lengths/fingers/feet/shield preserved; RH complete grasp and LH midpoint constant. Comfort60..110flex/.85reach andworkinghaft15..50mm approximategap are style selections. Actual4skin+sleeve equipmentpairs andwoodhaft/armor/shieldmustzero. No endpose, animation, sourcegripchange or authoracceptance.','result':None if winner is None else {k:v for k,v in winner.items() if k not in ('basis','shovel_world','shield_world')},'closest_mesh_rejections':best,'limitations':['17mm radius centerline gap is approximate; independent actual-surface proximity remains required.','Triangle edge narrowphase does not detect complete nesting or certify balance/hip/ankle cones.','Original distal selection excludes proximal65percent upperarm/intended shoulder joins.']}
(H/'out/fit_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('R33_INITIAL_POSE_DONE',json.dumps({k:summary[k] for k in ('pass','elapsed_s','counts','actual_side_mesh_tests')}),flush=True)
if sha(SOURCE)!=EXPECTED:raise RuntimeError('Protected p14 changed')
