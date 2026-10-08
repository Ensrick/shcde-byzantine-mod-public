"""R34 bounded ONE initial-pose fit from protected p14, never rejected R33.

Run on p14 with --measure-only or --fit. The frozen NativeGuard must calibrate
before importing the native R26 body helper. Both source closed-fist channel,
radius and finger invariants remain protected under declared signed orbital
turns; RH axial station is fixed and the declared LH axial offset is explicit.
Original LH skin identities refuse new skin; LH cloth contacts are
reported for pixel review, and the other three equipment pairs must be clear.
The predeclared cylindrical contact rule permits whole closed-grip orbital turns
 of whole45degree steps on the verified octagonal shaft, never an independent
hand/finger rotation. Optional elbow-bend styling is not an anatomical bound.
The saved proposal still requires independent reopening and author review.
"""
import bpy,json,math,sys,hashlib,argparse,time,itertools
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;REPO=H.parents[3]
sys.path.insert(0,str(H/'reference'))
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
from arm_solver import ArmSolver,wrist_decomp
SOURCE=H.parent/'dig_r20/out/key/p14.blend';REJECTED=H.parent/'dig_initial_pose_r33/out/initial_pose.blend'
KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
EXPECTED_SOURCE='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
EXPECTED_REJECTED='e3194cb2bb30b8a9c236e3cb65798406533683e6f580eaaade517c04b220bf4c'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vec(x):return [float(q) for q in x]
def mat(x):return [vec(q) for q in x]
def angle(A,B):return math.degrees(A.to_quaternion().rotation_difference(B.to_quaternion()).angle)
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=EXPECTED_SOURCE:raise ValueError('Initialize only from immutable p14')
if sha(REJECTED)!=EXPECTED_REJECTED:raise ValueError('Rejected R33 checkpoint changed')
K=json.loads(KEY.read_text());SOURCE_SHA=sha(SOURCE);REJECTED_SHA=sha(REJECTED)
def measures(label):
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world;sh=bpy.data.objects['B3_Shovel'];T=sh.matrix_world.copy();axis=T.to_3x3().col[2].normalized();solver=ArmSolver(rig,K)
 pitch=math.degrees(math.asin(-axis.z));az=math.degrees(math.atan2(axis.x,-axis.y));x=axis.cross(Vector((0,0,1))).normalized();y=axis.cross(x);canonical=Matrix((x,y,axis)).transposed();axial=canonical.inverted()@T.to_3x3().normalized();roll=math.degrees(math.atan2(axial[1][0],axial[0][0]));tip=T@Vector((0,0,1.3));arms={}
 for s in 'lr':
  S,E=[(W@pb[n+'_'+s].matrix).translation for n in ('upperarm','lowerarm')];M=W@pb['hand_'+s].matrix;a=wrist_decomp(s,S,E,M.translation,M.to_3x3(),solver.axes[s],axis);a.update(elbow_flexion_deg=180-math.degrees((S-E).angle(M.translation-E)),shoulder=vec(S),elbow=vec(E),wrist=vec(M.translation),hand_reach_fraction=(M.translation-S).length/sum(solver.lengths[s]),native_lengths_m=list(solver.lengths[s]),full_hand_rel_tool=mat(T.inverted()@M),clavicle_world=mat(W@pb['clavicle_'+s].matrix),clavicle_basis=mat(pb['clavicle_'+s].matrix_basis));arms[s]=a
 feet={s:{n:vec((W@pb[n+'_'+s].matrix).translation) for n in ('thigh','calf','foot','ball')} for s in 'lr'}
 footdelta=Vector(feet['r']['foot'])-Vector(feet['l']['foot']);footdelta.z=0
 return {'label':label,'tool':{'world':mat(T),'tip':vec(tip),'axis_toward_blade':vec(axis),'pitch_deg':pitch,'absolute_azimuth_deg':az,'rigid_axial_roll_deg':roll,'axis_ground_intersection':vec(tip+axis*(-tip.z/axis.z)) if axis.z<0 else None,'wood_local_z_m':[0,1.05],'nominal_tip_local_z_m':1.3},'arms':arms,'feet':feet,'right_from_left_ankles_horizontal':vec(footdelta.normalized()),'body_world':{n:mat(W@pb[n].matrix) for n in ('pelvis','spine_02','Head')},'original_solver_bounds':solver.bounds}
def fit_initial():
 # Calibration precedes the donor's rotation-mode and shield-parent changes.
 from guard_upper_body import NativeGuard
 guard=NativeGuard(bpy.data.objects['Shared_Humanoid_CC0_Rig'],K)
 original_strict=guard.audit(bpy.data.objects['Shared_Humanoid_CC0_Rig'])
 working_solver=ArmSolver(bpy.data.objects['Shared_Humanoid_CC0_Rig'],K,bounds={'l':{'supination':(-65,95)}}) if args.working_floor else None
 source_forearm_ids={};source_forearm_points={};inside_threshold=-20e-6
 def containment_receipt(points,planes,labels=None):
  if not points or not planes:raise ValueError('Nonempty forearm/body containment required')
  labels=list(range(len(points))) if labels is None else list(labels)
  distances=[max((point-centre).dot(normal) for centre,normal in planes) for point in points];inside=[labels[i] for i,value in enumerate(distances) if value<inside_threshold]
  return {'sample_count':len(points),'inside_sample_count':len(inside),'inside_sample_ids':inside,'minimum_max_outward_plane_m':min(distances),'inside_signed_distance_threshold_m':inside_threshold,'inside_examples':[{'sample_id':labels[i],'world_m':vec(points[i]),'max_outward_plane_m':value} for i,value in enumerate(distances) if value<inside_threshold][:8]}
 source_obj=bpy.data.objects['Male_Peasant_Arms'];source_eval=source_obj.evaluated_get(bpy.context.evaluated_depsgraph_get());source_mesh=source_eval.to_mesh()
 try:
  source_groups={group.name:group.index for group in source_obj.vertex_groups}
  for side in 'lr':
   group_id=source_groups['lowerarm_'+side]
   source_forearm_ids[side]=tuple(v.index for v in source_mesh.vertices if sum(g.weight for g in v.groups if g.group==group_id)>.5)
   if not source_forearm_ids[side]:raise ValueError('Empty immutable dominant forearm selection')
   source_forearm_points[side]=[source_eval.matrix_world@source_mesh.vertices[i].co for i in source_forearm_ids[side]]
 finally:source_eval.to_mesh_clear()
 import validate_cycle as checks
 from inspect_initial import closed_convex_surface
 source_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source_planes,_,source_hull=closed_convex_surface(checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],source_rig));source_forearm_reference={}
 for side in 'lr':
  E=(source_rig.matrix_world@source_rig.pose.bones['lowerarm_'+side].matrix).translation;W=(source_rig.matrix_world@source_rig.pose.bones['hand_'+side].matrix).translation
  source_forearm_reference[side]={'centreline':containment_receipt([E.lerp(W,i/32) for i in range(33)],source_planes),'forearm_dominated_skin':containment_receipt(source_forearm_points[side],source_planes,source_forearm_ids[side]),'hull':source_hull}
 import build_cycle as d
 if working_solver is not None:d.solver=working_solver
 from mathutils.bvhtree import BVHTree
 def body_pose(p,legs=True):
  # Local candidate-only whole-body sidebend; immutable donor is unchanged.
  # The source feet are re-solved after the coherent pelvis rotation.
  if not p.get('sidebend_deg',0) and not p.get('chest_turn_deg',0):return d.body(p,legs=legs)
  d.body(p,legs=False)
  turned_front=Matrix.Rotation(math.radians(p['turn']),3,'Z')@front
  if p.get('sidebend_deg',0):d.world_rot('pelvis',turned_front,p['sidebend_deg'])
  if p.get('chest_turn_deg',0):
   if p.get('chest_pivot_spine02',False):
    pivot=(d.W@d.pb['spine_02'].matrix).translation.copy();M=d.W@d.pb['spine_03'].matrix;R=Matrix.Rotation(math.radians(p['chest_turn_deg']),4,'Z');M=Matrix.Translation(pivot)@R@Matrix.Translation(-pivot)@M;d.pb['spine_03'].matrix=d.W.inverted()@M;bpy.context.view_layer.update()
   else:d.world_rot('spine_03',Vector((0,0,1)),p['chest_turn_deg'])
  knees={s:d.plant_leg(s) for s in 'lr'} if legs else {}
  d.shield.matrix_world=d.W@d.pb['spine_02'].matrix@d.shield_mount
  bpy.context.view_layer.update()
  return knees
 clock=time.monotonic();counts={};closest=[];winner=None;diagnostic_saved=None;native_count=mesh_count=0;last_circle_refusal={};analytic_refusals=[];body_tilts=[];reach_refusals=[];circle_cache={};right_guard_refusals=[];left_guard_refusals=[];complete_equipment_refusals=[];forearm_nesting_refusals=[];front_branch_classification=[]
 outdir=H/'out';outdir.mkdir(exist_ok=True)
 candidate_stem='initial_pose_v'+str(args.output_version)
 if (outdir/(candidate_stem+'.blend')).exists():raise ValueError('Fresh candidate output only; prior proposals and failed pixel evidence are immutable')
 case_path=H/('out/case_definition_v9.json' if args.legacy_case else 'case.json');case_sha=sha(case_path)
 expected_case='9ab57f38e2d39c04674e94d01a53afebb2e9011131e0fa7da4bf68fdf989960a' if args.legacy_case else '012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61'
 if case_sha!=expected_case or args.legacy_case==args.working_floor:raise ValueError('Predeclared target/contact/task-floor case mismatch')
 proof_files={H/'out/wood_contact_symmetry.py':'0e5bce956db5a1c27552ad0cc76a2465a33d5b9bd570831f0d2c6c0577eda127',H/'out/wood_contact_symmetry.json':'9bcaef1701ff3e6f6f98b1bd8b58ea5b81f80967daa994cb49b83d3a3e1360f1'}
 if any(sha(path)!=digest for path,digest in proof_files.items()):raise ValueError('Frozen both-hand source proof changed')
 before_fit_source_fist_proof=[{'path':path.relative_to(REPO).as_posix(),'sha256':digest} for path,digest in proof_files.items()]
 calibration_path=H.parent/'dig_grip_r14/surface_calibration.json';calibration=json.loads(calibration_path.read_text())
 source_channel_station={s:(d.G[s]@Matrix(calibration[s]['channel_hand_local'])).translation.z for s in 'lr'}
 octants=[-135,-90,-45,0,45,90,135,180]
 original_wood=[v.co.copy() for v in d.shovel.data.vertices[:16]];orbital=Matrix.Rotation(math.radians(-45),4,'Z');symmetry_rows=[]
 wooden_faces={frozenset(p.vertices) for p in d.shovel.data.polygons if all(i<16 for i in p.vertices)}
 for phi in octants:
  spin=Matrix.Rotation(math.radians(phi),4,'Z');mapping=[];symmetry_error=0
  for v in original_wood:
   spun=spin@v;i=min(range(16),key=lambda j:(original_wood[j]-spun).length);mapping.append(i);symmetry_error=max(symmetry_error,(original_wood[i]-spun).length)
  symmetry_faces=all(frozenset(mapping[i] for i in face) in wooden_faces for face in wooden_faces)
  row={'local_Z_turn_deg':phi,'maximum_vertex_mapping_error_m':symmetry_error,'unique_vertex_mapping':len(set(mapping))==16,'polygon_sets_preserved':symmetry_faces,'vertex_mapping':mapping};symmetry_rows.append(row)
  if symmetry_error>2e-6 or len(set(mapping))!=16 or not symmetry_faces:raise ValueError('Actual octagonal wood symmetry verification failed')
 wood_symmetry={'original_wood_vertices':16,'octants':symmetry_rows,'source_asset_unchanged':True}
 print('R34_WOOD_SYMMETRY',json.dumps(wood_symmetry),flush=True)
 def count(n):counts[n]=counts.get(n,0)+1
 def circles(s,S,M,T,hull):
  last_circle_refusal[s]=None
  try:C,r,u=d.solver._circle(s,S,M.translation)
  except ValueError:return []
  down=Vector((0,0,-1));g=down-u*down.dot(u)
  if g.length<1e-8:return []
  g.normalize();w=u.cross(g);rows=[];best_refusal=None
  for phi in range(-180,180,1 if args.refine_equipment or args.local_target or args.front_left else 3):
   E=C+r*(g*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
   a=wrist_decomp(s,S,E,M.translation,M.to_3x3(),d.solver.axes[s],T.to_3x3().col[2])
   if a is None:continue
   a['elbow_flexion']=180-math.degrees((S-E).angle(M.translation-E))
   # Elbow-bend styling is reported, never a replacement for original caps.
   margin=min(min(a[n]-lo,hi-a[n]) for n,(lo,hi) in d.solver.bounds[s].items())
   ellipse=(a['extension']/25)**2+(a['deviation_radial']/12)**2
   violation=max(0,ellipse-.995,(abs(a['supination'])-64.9)/65,(.03-margin)/40)
   if best_refusal is None or violation<best_refusal['normalized_violation']:
    best_refusal={'normalized_violation':violation,'original_bound_minimum_margin_deg':margin,'wrist_ellipse':ellipse,'wrist':a,'phi_deg':phi,'E_world_m':vec(E),'S_world_m':vec(S),'W_world_m':vec(M.translation)}
   if margin<.03 or abs(a['supination'])>64.9 or ellipse>.995:continue
   gaps=[]
   for P in [S.lerp(E,.65),S.lerp(E,.75),S.lerp(E,.85),E,E.lerp(M.translation,.2),E.lerp(M.translation,.5),E.lerp(M.translation,.8)]:
    hit=hull.find_nearest(P)
    if hit:gaps.append(hit[3] if (P-hit[0]).dot(hit[1])>=0 else -hit[3])
   pointgap=min(gaps,default=9)
   # A closed convex point proxy orders geometry; actual skin/cloth decides.
   # It may include coat concavities and is not an additional anatomy bound.
   if pointgap<=.005:count('forearm_centerline_inside_conservative_hull_'+s)
   # Geometry only orders branches; it cannot replace actual combined meshes.
   score=-pointgap*30+ellipse*.1+abs(a['supination'])*.0002+(E-d.base_E[s]).length*.015
   rows.append((score,E,a,ellipse,phi,pointgap))
  last_circle_refusal[s]=best_refusal
  return sorted(rows,key=lambda q:q[0])
 def equipment(s):
  arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
  return {s+'_'+n:checks.overlap_report(arm,checks.evaluated_triangles([name],d.rig))['narrow_phase'] for n,name in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]}
 def total(rows):return sum(q['crossing']+q['coplanar_overlap']+q['touching'] for q in rows.values())
 def crossings(name):
  arm=checks.evaluated_triangles([name],d.rig,'l',distal=True);torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);faces=set()
  for ia,ib in arm['tree'].overlap(torso['tree']):
   if checks.triangle_pair_kind([arm['verts'][i] for i in arm['faces'][ia]],[torso['verts'][i] for i in torso['faces'][ib]])=='crossing':faces.add(tuple(arm['faces'][ia]))
  return faces
 def crossing_detail(name):
  faces=crossings(name);obj=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get());me=obj.to_mesh();me.calc_loop_triangles();lookup={tuple(t.vertices):i for i,t in enumerate(me.loop_triangles)};selected=sorted(faces,key=lambda q:lookup.get(q,-1));examples=[]
  for q in selected[:8]:examples.append({'loop_triangle':lookup.get(q),'original_vertex_indices':list(q),'centroid_world_m':vec(sum((obj.matrix_world@me.vertices[i].co for i in q),Vector())/3)})
  obj.to_mesh_clear();return {'crossing_face_count':len(faces),'examples':examples,'new_face_count':len(faces-original_join[name]),'source_inherited_face_count':len(faces&original_join[name])}
 original_join={n:crossings(n) for n in ['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L']}
 def allowed_mesh(rows):
  if any(total({n:q}) for n,q in rows.items() if n!='l_cuirass'):return False,None
  actual={n:crossings(n) for n in original_join}
  detail={n:{'source_faces':[list(q) for q in sorted(original_join[n])],'actual_faces':[list(q) for q in sorted(actual[n])],'new_faces':[list(q) for q in sorted(actual[n]-original_join[n])],'inherited_faces':[list(q) for q in sorted(actual[n]&original_join[n])]} for n in actual}
  # Restore the unchanged original R31 inspector: added LH cloth is reported
  # for native pixel review, while added skin refuses. Failed stricter receipts
  # are frozen rather than rewritten to claim their old tests passed.
  if actual['Male_Peasant_Arms']-original_join['Male_Peasant_Arms']:return False,detail
  return True,{'rule':'Original p14 LH skin identities only; left cloth interfaces report-only for native rendered review. Other three combined equipment pairs zero.','uses_inherited_skin':bool(actual['Male_Peasant_Arms']),'left_cloth_report_only':True,'objects':detail}
 def side_ok(report,s):
  failures=[f for f in report['failures'] if f.get('side') in (None,s) or f.get('side','').endswith('_'+s)]
  if failures:
   for f in failures:count('guard_'+s+':'+f['check'])
  return not failures
 def forearm_outside_cuirass(s):
  # Surface crossings alone miss a limb wholly enclosed by an open garment.
  # Test exposed forearm-dominated skin samples and the distal centreline
  # against a memory-only, closed conservative evaluated cuirass envelope.
  planes,_,hull_receipt=closed_convex_surface(checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig))
  E=(d.W@d.pb['lowerarm_'+s].matrix).translation;W=(d.W@d.pb['hand_'+s].matrix).translation
  centreline=containment_receipt([E.lerp(W,i/32) for i in range(33)],planes)
  obj=bpy.data.objects['Male_Peasant_Arms'];eo=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
  try:
   me.calc_loop_triangles();keep=set(source_forearm_ids[s]);triangles=[tuple(t.vertices) for t in me.loop_triangles if all(i in keep for i in t.vertices)];used=sorted(keep);world={i:eo.matrix_world@me.vertices[i].co for i in used};points=[world[i] for i in used]
   skin=containment_receipt(points,planes,used)
  finally:eo.to_mesh_clear()
  new_centres=sorted(set(centreline['inside_sample_ids'])-set(source_forearm_reference[s]['centreline']['inside_sample_ids']));new_skin=sorted(set(skin['inside_sample_ids'])-set(source_forearm_reference[s]['forearm_dominated_skin']['inside_sample_ids']))
  return {'passed':not new_centres and not new_skin,'new_inside_centerline_sample_ids':new_centres,'new_inside_skin_vertex_ids':new_skin,'centreline':centreline,'forearm_dominated_skin':skin,'hull':hull_receipt,'source_reference':source_forearm_reference[s],'selected_skin_triangles':len(triangles),'selected_skin_original_vertex_indices':used,'scope':'Frozen untouched-p14 native lowerarm weight>0.5 vertex selection excludes inherited proximal upperarm joins. No new enclosed identity among33 centreline points and actual source-selected skin vertices; inside threshold−20µm. Original NativeGuard and contacts unchanged.'}
 case=json.loads(case_path.read_text());ft=case['foot_target'];toe=Vector(ft['left_distal_toe_world_m']);right=Vector(ft['anatomical_right_world']);front=Vector(ft['anatomical_forward_world'])
 clearance=case['initial_forearm_body_clearance']
 if clearance['sides']!=['l','r'] or clearance['centerline_samples']!=33 or clearance['skin_weight_threshold_exclusive']!=.5 or clearance['inside_signed_distance_threshold_m']!=inside_threshold or clearance['maximum_new_inside_centerline_samples'] or clearance['maximum_new_inside_forearm_skin_vertices']:raise ValueError('Predeclared forearm clearance rule mismatch')
 if any(case['cylindrical_contact_rule']['allowed_'+s+'_orbital_turn_degrees']!=octants for s in ('LH','RH')):raise ValueError('Frozen gripturn domain mismatch')
 targets=[];bodies=[]
 # Small, conservative coupled girdle changes. Combined rotation stays <8 deg.
 clavs=[(0,0,0,0),(4,4,4,0)]
 # Target rectangle moved explicitly before fitting; all guards are unchanged.
 # A modest forward digging spot can put supported forearms ahead of the coat.
 placements=[] if args.front_left or args.refine_equipment or args.local_target or args.diagnostic_ar else ([(.14,-.04,0,10),(.08,0,0,0),(.08,-.04,.06,0),(.04,0,.06,0)] if args.sidebend else [(.14,-.04,0,10),(.14,0,0,0),(.14,-.04,0,0),(.18,-.12,0,0),(.18,-.08,.04,-10)])
 for (drop,shift,forward,turn),lean,cl,sidebend in itertools.product(placements,(-8,-16),clavs,(-10,-15,-20) if args.sidebend else (0,)):
  b={'lean':lean,'drop':drop,'forward':forward,'shift':shift,'turn':turn,'shoulder_l':cl[0],'shoulder_drop_l':cl[1],'shoulder_r':cl[2],'shoulder_drop_r':cl[3],'sidebend_deg':sidebend}
  try:body_pose(b,legs=True)
  except ValueError as ex:count('planted_leg_refusal:'+str(ex));continue
  P=(d.W@d.pb['pelvis'].matrix).translation;U=(d.W@d.pb['spine_03'].matrix).translation;A=U-P;F=Matrix.Rotation(math.radians(turn),3,'Z')@front
  tilt={'params':b,'pelvis_to_upper_spine_inclination_deg':math.degrees(math.atan2(Vector((A.x,A.y,0)).length,A.z)),'signed_forward_inclination_deg':math.degrees(math.atan2(A.dot(F),A.z)),'pelvis_world_m':vec(P),'upper_spine_world_m':vec(U)};body_tilts.append(tilt)
  if tilt['signed_forward_inclination_deg']<-.05:count('backward_torso_refusal');continue
  bodies.append((b,{s:(d.W@d.pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'},d.torso_envelope(),(P.z-.10,U.z+.12)))
 # Interleave pitches and near-foot placements rather than exhaust one family.
 left_modes=(0,-90,-135,-45,45,90,135,180);right_modes=(0,45,-45,90,-90,135,-135,180)
 modes=[(left_modes[i],right_modes[(i+j)%8],roll) for roll in (-25,-30,-35,25,30,35) for j in range(8) for i in range(8)]
 # Interleave front distances within each orbit family instead of one cluster.
 trial_tools=[] if args.front_left or args.refine_equipment or args.local_target or args.diagnostic_ar else [(pitch,yaw,roll,slide,hover,r_off,f_off,turn_l,turn_r) for turn_l,turn_r,roll in modes for pitch,yaw,slide,hover,r_off,f_off in ((45,-20,.18,.18,.22,.25),(45,-20,.18,.18,.16,.25),(55,0,.12,.18,.16,.25),(55,0,.08,.12,.16,.25))]
 role_transition=[]
 for pitch in (45,50,55):
  for roll in (-20,-15,-10,-7.5,-5,-2.5,0,5,10):
   R=d.tool_from_tip({'pitch':pitch,'yaw':0,'roll':roll,'tip':[0,0,0]})
   z={s:((R@(orbital@d.G[s] if s=='l' else d.G[s])).to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'}
   role_transition.append({'pitch_deg':pitch,'tool_roll_deg':roll,'palm_normal_world_z':z,'roles_passed':z['l']>0 and z['r']<0})
 for pitch,yaw,roll,slide,hover,r_off,f_off,turn_l,turn_r in trial_tools:
  if time.monotonic()-clock>30:count('bounded_existing_analytic_screen_deadline');break
  p={'pitch':pitch,'yaw':yaw,'roll':roll,'tip':[0,0,0],'slide_l':slide,'grip_turn_l_deg':turn_l,'grip_turn_r_deg':turn_r};T=d.tool_from_tip(p);axis=T.to_3x3().col[2];Q=toe+right*r_off+front*f_off;Q.z=0;tip=Q-axis*(hover/-axis.z);p['tip']=vec(tip);T=d.tool_from_tip(p)
  G={s:Matrix.Rotation(math.radians(turn_l if s=='l' else turn_r),4,'Z')@d.G[s] for s in 'lr'};G['l'].translation.z-=slide;M={s:T@G[s] for s in 'lr'}
  palm={s:(M[s].to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'}
  if palm['l']<=0 or palm['r']>=0:count('source_palm_roles');continue
  for b,S,hull,band in bodies:
   shaft_gaps=[]
   for i in range(13):
    source_low=source_channel_station['r'];source_high=source_channel_station['l']-slide
    C=T@Vector((0,0,source_low+(source_high-source_low)*i/12))
    if band[0]<=C.z<=band[1]:
     hit=hull.find_nearest(C)
     if hit:shaft_gaps.append(hit[3] if (C-hit[0]).dot(hit[1])>=0 else -hit[3])
   proxy_haft=min(shaft_gaps,default=9)
   if proxy_haft>.125 or proxy_haft<.015:count('shaft_far_or_nested_proxy');continue
   unreachable=[s for s in 'lr' if (M[s].translation-S[s]).length>=sum(d.solver.lengths[s])-.001]
   if unreachable:
    count('reach:'+','.join(unreachable));row={'params':{**b,**p},'arms':{s:{'shoulder_world_m':vec(S[s]),'wrist_world_m':vec(M[s].translation),'distance_m':(M[s].translation-S[s]).length,'maximum_length_m':sum(d.solver.lengths[s]),'vertical_separation_m':S[s].z-M[s].translation.z,'reach_excess_m':(M[s].translation-S[s]).length-sum(d.solver.lengths[s])} for s in 'lr'}}
    reach_refusals.append(row);reach_refusals.sort(key=lambda q:max(v['reach_excess_m'] for v in q['arms'].values()));reach_refusals[:]=reach_refusals[:4];continue
   wrist_gaps={}
   for s in 'lr':
    hit=hull.find_nearest(M[s].translation);wrist_gaps[s]=hit[3] if (M[s].translation-hit[0]).dot(hit[1])>=0 else -hit[3]
   if min(wrist_gaps.values())<.005:count('hand_target_behind_outfit')
   cs={}
   for s in 'lr':
    cache_key=(s,tuple(b.values()),pitch,yaw,roll,slide,hover,r_off,f_off,turn_l if s=='l' else turn_r)
    if cache_key not in circle_cache:
     rows=circles(s,S[s],M[s],T,hull);circle_cache[cache_key]=(rows,last_circle_refusal.get(s))
    cs[s],last_circle_refusal[s]=circle_cache[cache_key]
   if not cs['l'] and cs['r'] and last_circle_refusal.get('l'):
    analytic_refusals.append({'params':{**b,**p},'LH_closest_wrist_refusal':last_circle_refusal['l'],'RH_viable_analytic_poles':len(cs['r'])})
    analytic_refusals.sort(key=lambda q:q['LH_closest_wrist_refusal']['normalized_violation']);analytic_refusals[:]=analytic_refusals[:4]
   if not all(cs.values()):count('strict_analytic:'+','.join(s for s in 'lr' if not cs[s]));continue
   # Wrist exteriority is first ordering evidence, never a widened joint gate.
   # Exterior wrists and unclamped elbow/forearm signed gaps order candidates
   # before distance/style; they never replace native contact acceptance.
   score=(min(wrist_gaps.values())<.025,-min(wrist_gaps.values()),-min(cs[s][0][5] for s in 'lr'),proxy_haft,cs['l'][0][0]+cs['r'][0][0]+slide*.8+abs(roll)*.002+b['drop']*.5+abs(r_off-.16))
   targets.append((score,{**b,**p},T.copy(),M,cs,palm,vec(Q)))
  if time.monotonic()-clock>30:count('geometry_time_budget');break
 if args.refine_equipment:
  # Retained native guard passes have clear LH skin/tool/body contact. Change
  # only the RH girdle and enumerate dispersed original-capped RH poles.
  targets=[]
  seed_inputs=[outdir/'fit_summary_v2_failed_AB_sidebend.json']
  seeds=[]
  for input_path in seed_inputs:
   rows=json.loads(input_path.read_text())['complete_guarded_equipment_refusals']
   rows=[row for row in rows if total({k:v for k,v in row['all_four_combined_mesh_pairs'].items() if k.startswith('l_')})==0]
   if rows:seeds.extend(sorted(rows,key=lambda row:row['right_pair_contact_count'])[:2])
  for pro,dep in ((4,0),(6,0),(4,-4),(6,-4),(4,4),(6,4),(0,0),(-4,0)):
   for seed in seeds:
    p={**seed['params'],'shoulder_r':pro,'shoulder_drop_r':dep};body_pose(p,legs=True);T=Matrix(seed['shovel_world']);M={s:Matrix(seed['complete_target_hand_matrices_world'][s]) for s in 'lr'};hull=d.torso_envelope();S={s:(d.W@d.pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
    E=Vector(seed['elbow_guides_world']['l']);a=wrist_decomp('l',S['l'],E,M['l'].translation,M['l'].to_3x3(),d.solver.axes['l'],T.to_3x3().col[2]);cs={'l':[(0,E,a,(a['extension']/25)**2+(a['deviation_radial']/12)**2,0,0)],'r':circles('r',S['r'],M['r'],T,hull)}
    if not cs['r']:count('local_RH_analytic_refusal');continue
    shield_tree=d.tree(d.shield.name)
    def shield_distance(row):
     e=row[1];points=[e,e.lerp(M['r'].translation,.2),e.lerp(M['r'].translation,.5),e.lerp(M['r'].translation,.8)]
     return min((shield_tree.find_nearest(point)[3] for point in points),default=0)
    cs['r'].sort(key=lambda row:-shield_distance(row))
    palm={s:(M[s].to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'};axis=T.to_3x3().col[2];tip=Vector(p['tip']);Q=tip+axis*(-tip.z/axis.z)
    targets.append(((0,0,0,0,0),p,T,M,cs,palm,vec(Q)))
  count('retained_native_seed_inputs:'+str(len(seeds)))
 if args.local_target:
  targets=[];seed_input=outdir/'fit_summary_v2_failed_AC_sidebend_RH.json';seeds=json.loads(seed_input.read_text())['complete_guarded_equipment_refusals'][:2]
  for r_off,f_off in ((.18,.275),(.20,.275),(.20,.30),(.22,.275),(.18,.30),(.22,.30)):
   for seed in seeds:
    p=seed['params'].copy();body_pose(p,legs=True);T=d.tool_from_tip(p);axis=T.to_3x3().col[2];Q=toe+right*r_off+front*f_off;Q.z=0;p['tip']=vec(Q-axis*(.18/-axis.z));T=d.tool_from_tip(p)
    G={s:Matrix.Rotation(math.radians(p['grip_turn_'+s+'_deg']),4,'Z')@d.G[s] for s in 'lr'};G['l'].translation.z-=p['slide_l'];M={s:T@G[s] for s in 'lr'};S={s:(d.W@d.pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};hull=d.torso_envelope();cs={s:circles(s,S[s],M[s],T,hull) for s in 'lr'}
    if not all(cs.values()):count('local_target_analytic_refusal');continue
    shield_tree=d.tree(d.shield.name)
    def shield_distance(row):
     e=row[1];points=[e,e.lerp(M['r'].translation,.2),e.lerp(M['r'].translation,.5),e.lerp(M['r'].translation,.8)]
     return min((shield_tree.find_nearest(point)[3] for point in points),default=0)
    cs['r'].sort(key=lambda row:-shield_distance(row));palm={s:(M[s].to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'}
    targets.append(((0,0,0,0,0),p,T,M,cs,palm,vec(Q)))
  count('local_target_seed_inputs:'+str(len(seeds)))
 if args.diagnostic_ar or args.ar_front:
  source_row=json.loads((outdir/'fit_summary_v3_failed_AR_positive_leg_skin.json').read_text())['closest_actual_left_mesh_rejections'][0]
  local_variants=list(itertools.product((32.5,35),((7,0),(7.5,0),(7,1),(7.5,1),(7,2),(7.5,2),(6,2)),octants)) if args.ar_best_narrow else list(itertools.product((22.5,25,27.5,30),((4,4),(6,4),(4,2),(6,2),(4,0),(2,4),(2,2)),octants)) if args.ar_girdle else [(source_row['params']['roll'],(source_row['params']['shoulder_l'],source_row['params']['shoulder_drop_l']),orbit_r) for orbit_r in (octants if args.diagnostic_ar else (0,45))]
  for roll,(left_pro,left_dep),orbit_r in local_variants:
   p={**source_row['params'],'roll':roll,'shoulder_l':left_pro,'shoulder_drop_l':left_dep,'grip_turn_r_deg':orbit_r};body_pose(p,legs=True);T=d.tool_from_tip(p);G={s:Matrix.Rotation(math.radians(p['grip_turn_'+s+'_deg']),4,'Z')@d.G[s] for s in 'lr'};G['l'].translation.z-=p['slide_l'];M={s:T@G[s] for s in 'lr'};S={s:(d.W@d.pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};hull=d.torso_envelope();palm={s:(M[s].to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'}
   if palm['l']<=0 or palm['r']>=0:count('AR_roles');continue
   cs={}
   for s in 'lr':
    cache_key=('AR',s,roll,left_pro,left_dep,p['grip_turn_'+s+'_deg'])
    if cache_key not in circle_cache:circle_cache[cache_key]=circles(s,S[s],M[s],T,hull)
    cs[s]=list(circle_cache[cache_key])
   if args.diagnostic_ar:
    E=Vector(source_row['analytic_elbow_world']);a=wrist_decomp('l',S['l'],E,M['l'].translation,M['l'].to_3x3(),d.solver.axes['l'],T.to_3x3().col[2]);cs['l']=[(0,E,a,source_row['guard_arm']['wrist_ellipse'],0,source_row['centerline_signed_gap_m'])]
   else:cs['l'].sort(key=lambda row:(row[1].y,abs(row[1].x-Vector(source_row['analytic_elbow_world']).x)))
   if not all(cs.values()):count('AR_analytic_refusal');continue
   tip=Vector(p['tip']);axis=T.to_3x3().col[2];Q=tip+axis*(-tip.z/axis.z);targets.append(((cs['l'][0][1].y,0,0,0,0),p,T,M,cs,palm,vec(Q)))
 if args.unbanked or args.exact_banked:
  # Two neutral-elbow-derived tool targets only. Source anatomy and every
  # native/contact/containment gate remain unchanged; no dense circle scan.
  seed=json.loads((outdir/'initial_pose_v2.json').read_text())
  Q=Vector(seed['target_geometry']['shaft_axis_ground_ray']['ground_world_m']);Q.z=0
  if args.exact_banked:
   if args.leg_skin_refine:contexts=[((27.5,.12,.18),.14,-.04,-25,orbit_r,0,-20,0,None,lean,0,4,extra_drop) for lean,extra_drop,orbit_r in itertools.product((22,24),(.015,.025),(0,45))]
   elif args.skin_refine:contexts=[((27.5,.12,.18),.14,-.04,-25,orbit_r,0,-20,0,None,lean,back,pro) for lean,back,pro,orbit_r in itertools.product((20,24),(0,.01,.02),(4,6),(0,45))]
   elif args.parent_pitch:contexts=[((27.5,.12,.18),.14,-.04,-25,orbit_r,0,bank,0,None,lean) for lean,bank,orbit_r in itertools.product((8,12,16) if args.positive_pitch else (-8,0,-24),(-15,-20) if args.positive_pitch else (-20,),(0,45))]
   elif args.sole_roll_refine:contexts=[((roll,.12,.18),.14,-.04,chest,orbit_r,0,bank,0,None) for bank,chest,roll,orbit_r in itertools.product((-15,-20),(-25,-30),(27.5,35),(0,45))]
   elif args.independent_seed:contexts=[((35,.12,.18),.18,-.04,0,45,.10,0,-45,.10)]
   else:contexts=[((27.5,.12,.18),.14+dz,-.04+dx,chest,orbit_r,dy,-20,0,None) for chest,orbit_r,(dx,dy,dz) in itertools.product((-20,-15,-25),(0,45),((0,0,0),(-.0055847,.0147147,.0051135)))]
  else:contexts=[(*v,0,0,0,None) for v in itertools.product(((35,.16,.08),(27.5,.12,.18)),(.14,.20,.24,.28),(-.04,-.08),(0,-10,-20),(0,45,90))]
  if args.parent_pitch:
   baseline={**seed['params'],'lean':-16,'sidebend_deg':-20,'chest_turn_deg':-25,'chest_pivot_spine02':True};body_pose(baseline,legs=True);baseline_left_S=(d.W@d.pb['upperarm_l'].matrix).translation.copy()
  for context in contexts:
   (roll,hover,slide),drop,shift,chest,orbit_r,world_y,bank,orbit_l,new_right=context[:9];lean=context[9] if len(context)>9 else -16;extra_back=context[10] if len(context)>10 else 0;left_pro=context[11] if len(context)>11 else seed['params']['shoulder_l']
   if new_right is not None:Q=toe+right*new_right+front*.30;Q.z=0
   p={**seed['params'],'sidebend_deg':bank,'lean':lean,'drop':drop,'shift':shift,'forward':world_y,'chest_turn_deg':chest,'chest_pivot_spine02':args.exact_banked,'roll':roll,'slide_l':slide,'shoulder_l':left_pro,'grip_turn_l_deg':orbit_l,'grip_turn_r_deg':orbit_r}
   if args.parent_pitch:
    body_pose(p,legs=False);delta=baseline_left_S-(d.W@d.pb['upperarm_l'].matrix).translation;p['shift']+=delta.x;p['forward']+=delta.y+extra_back;p['drop']-=delta.z;p['parent_pitch_shoulder_compensation_world_m']=vec(delta);p['additional_world_Y_back_m']=extra_back
    if args.leg_skin_refine:p['drop']+=context[12];p['additional_pelvis_drop_m']=context[12]
   row={'params':p,'scope':'Neutral-elbow local-neighbor geometry. Physical wrist classification is read-only; original task floors are never bypassed for native apply.'};front_branch_classification.append(row)
   try:knees=body_pose(p,legs=True)
   except ValueError as ex:row['body_refusal']=str(ex);count('unbanked_body_refusal');continue
   T=d.tool_from_tip(p);axis=T.to_3x3().col[2];p['tip']=vec(Q-axis*(hover/-axis.z));T=d.tool_from_tip(p)
   G={s:Matrix.Rotation(math.radians(p['grip_turn_'+s+'_deg']),4,'Z')@d.G[s] for s in 'lr'};G['l'].translation.z-=slide;M={s:T@G[s] for s in 'lr'}
   palm={s:(M[s].to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'};row['world_palm_normal_z']=palm;row['knees_deg']=knees
   if palm['l']<=0 or palm['r']>=0:count('unbanked_palm_roles');row['refusal']='palm_roles';continue
   S={s:(d.W@d.pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};planes,_,_=closed_convex_surface(checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig));cs={};row['arms']={};F=Matrix.Rotation(math.radians(p['turn']),3,'Z')@front
   for s in 'lr':
    f=(M[s].to_3x3()@d.solver.axes[s][0]).normalized();ideal=M[s].translation-f*d.solver.lengths[s][1];info={'S_world_m':vec(S[s]),'W_world_m':vec(M[s].translation),'ideal_E_world_m':vec(ideal),'hand_forward_world':vec(f),'upperarm_length_residual_m':(ideal-S[s]).length-d.solver.lengths[s][0],'sphere_span_m':(M[s].translation-S[s]).length,'full_span_m':sum(d.solver.lengths[s]),'ideal_forearm_cuirass':containment_receipt([ideal.lerp(M[s].translation,i/32) for i in range(33)],planes),'local_poles':[]};row['arms'][s]=info;cs[s]=[]
    try:C,r,u=d.solver._circle(s,S[s],M[s].translation)
    except ValueError as ex:info['sphere_refusal']=str(ex);continue
    v=ideal-C;v-=u*v.dot(u)
    if v.length<1e-8:info['projection_refusal']='neutral direction singular';continue
    v.normalize();w=u.cross(v)
    for pole in (0,-3,3,-6,6,-10,10,-15,15,-25,25):
     E=C+r*(v*math.cos(math.radians(pole))+w*math.sin(math.radians(pole)));a=wrist_decomp(s,S[s],E,M[s].translation,M[s].to_3x3(),d.solver.axes[s],axis)
     if a is None:continue
     a['elbow_flexion']=180-math.degrees((S[s]-E).angle(M[s].translation-E));ellipse=(a['extension']/25)**2+(a['deviation_radial']/12)**2;physical=ellipse<=1 and abs(a['supination'])<=65;line=containment_receipt([E.lerp(M[s].translation,i/32) for i in range(33)],planes);outside=not line['inside_sample_count'];failures=[n for n,(lo,hi) in d.solver.bounds[s].items() if not lo<=a[n]<=hi];floor_only=s=='l' and bool(failures) and all((n=='supination' and a[n]<30) or (n=='extension' and a[n]<0) for n in failures);margin=min(min(a[n]-lo,hi-a[n]) for n,(lo,hi) in d.solver.bounds[s].items());frontward=(E-S[s]).dot(F)
     legacy_failures=[n for n,(lo,hi) in d.solver.bounds[s].items() if not (30 if s=='l' and n=='supination' else lo)<=a[n]<=hi]
     legacy_floor_only=s=='l' and bool(legacy_failures) and all((n=='supination' and a[n]<30) or (n=='extension' and a[n]<0) for n in legacy_failures)
     item={'pole_offset_deg':pole,'E_world_m':vec(E),'wrist':a,'wrist_ellipse':ellipse,'physical_wrist_passed':physical,'declared_task_failures':failures,'original_task_failures':legacy_failures,'only_LH_task_floors_failed':legacy_floor_only,'forward_of_shoulder_m':frontward,'centreline':line};info['local_poles'].append(item)
     if physical and outside and floor_only:count('unbanked_outside_physical_LH_floor_only')
     if margin<.03 or abs(a['supination'])>64.9 or ellipse>.995:continue
     gap=line['minimum_max_outward_plane_m'];score=(E-ideal).length-gap*2;cs[s].append((score,E,a,ellipse,pole,gap))
    if args.parent_pitch:cs[s]=circles(s,S[s],M[s],T,d.torso_envelope())
    cs[s].sort(key=lambda q:q[0]);info['original_and_neutral_local_pole_count']=len(cs[s])
   if not all(cs.values()):count('unbanked_analytic_refusal');continue
   score=(cs['l'][0][5]<0,-cs['l'][0][5],sum(abs(row['arms'][s]['upperarm_length_residual_m']) for s in 'lr'),drop,abs(chest));targets.append((score,p,T,M,cs,palm,vec(Q)))
  count('unbanked_two_hold_targets')
 if args.front_left and not args.unbanked and not args.exact_banked and not args.diagnostic_ar and not args.ar_front and not args.final_au:
  targets=[];seed_input=outdir/'initial_pose_v2.json';seed=json.loads(seed_input.read_text())
  contexts=[(seed['params']['roll'],45,0,hover,drop,slide,orbit_l) for hover,drop,slide,orbit_l in itertools.product((.12,.14,.16),(.18,.20),(0,.08,.12,.18),(-90,-135,0))] if args.lower_hold else [(roll,orbit_r,chest_turn,.18,seed['params']['drop'],seed['params']['slide_l'],0) for roll,orbit_r,chest_turn in itertools.product((20,25) if args.chest_twist else (20,25,30,35),(45,90),(10,20) if args.chest_twist else (0,))]
  for roll,orbit_r,chest_turn,hover,drop,slide,orbit_l in contexts:
   p={**seed['params'],'roll':roll,'grip_turn_l_deg':orbit_l,'grip_turn_r_deg':orbit_r,'chest_turn_deg':chest_turn,'drop':drop,'slide_l':slide};knees=body_pose(p,legs=True);T=d.tool_from_tip(p)
   if args.lower_hold:
    axis=T.to_3x3().col[2];Q=Vector(seed['target_geometry']['shaft_axis_ground_ray']['ground_world_m']);Q.z=0;p['tip']=vec(Q-axis*(hover/-axis.z));T=d.tool_from_tip(p)
   G={s:Matrix.Rotation(math.radians(p['grip_turn_'+s+'_deg']),4,'Z')@d.G[s] for s in 'lr'};G['l'].translation.z-=p['slide_l'];M={s:T@G[s] for s in 'lr'};palm={s:(M[s].to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'}
   row={'params':p,'world_palm_normal_z':palm,'source_calibrated_contacts_only':True,'scope':'Read-only physical wrist/closed-coat centreline classification. No task-floor bypass, native apply, save or full NativeGuard/skin certification.'};front_branch_classification.append(row)
   if palm['l']<=0 or palm['r']>=0:count('local_front_palm_roles');row['refusal']='palm_roles';continue
   S={s:(d.W@d.pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};hull=d.torso_envelope();cs={s:circles(s,S[s],M[s],T,hull) for s in 'lr'}
   row['independent_sphere_reach']={s:{'S_world_m':vec(S[s]),'W_world_m':vec(M[s].translation),'distance_m':(M[s].translation-S[s]).length,'fixed_arm_lengths_m':list(d.solver.lengths[s]),'full_span_m':sum(d.solver.lengths[s])} for s in 'lr'};row['closest_original_and_neutral_wrist_refusal']={s:last_circle_refusal[s] for s in 'lr'};row['strict_analytic_pole_counts']={s:len(cs[s]) for s in 'lr'}
   F=Matrix.Rotation(math.radians(p['turn']),3,'Z')@front
   if args.lower_hold:
    planes,_,_=closed_convex_surface(checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig));row['ideal_neutral_elbows']={};row['knees_deg']=knees
    for s in 'lr':
     f=(M[s].to_3x3()@d.solver.axes[s][0]).normalized();Eideal=M[s].translation-f*d.solver.lengths[s][1];neutral={'hand_forward_world':vec(f),'ideal_E_world_m':vec(Eideal),'ideal_upperarm_distance_m':(Eideal-S[s]).length,'native_upperarm_length_m':d.solver.lengths[s][0],'upperarm_length_residual_m':(Eideal-S[s]).length-d.solver.lengths[s][0],'ideal_forearm_cuirass':containment_receipt([Eideal.lerp(M[s].translation,i/32) for i in range(33)],planes)}
     try:C,r,u=d.solver._circle(s,S[s],M[s].translation)
     except ValueError as ex:neutral['sphere_refusal']=str(ex)
     else:
      direction=Eideal-C;direction-=u*direction.dot(u);Eproject=C+r*direction.normalized();a=wrist_decomp(s,S[s],Eproject,M[s].translation,M[s].to_3x3(),d.solver.axes[s],T.to_3x3().col[2]);a['elbow_flexion']=180-math.degrees((S[s]-Eproject).angle(M[s].translation-Eproject));neutral.update(nearest_circle_E_world_m=vec(Eproject),projected_wrist=a,projected_wrist_ellipse=(a['extension']/25)**2+(a['deviation_radial']/12)**2,projected_forearm_cuirass=containment_receipt([Eproject.lerp(M[s].translation,i/32) for i in range(33)],planes));cs[s].sort(key=lambda q:(q[1]-Eideal).length)
     row['ideal_neutral_elbows'][s]=neutral
    if all(cs.values()):
     axis=T.to_3x3().col[2];tip=Vector(p['tip']);Q=tip+axis*(-tip.z/axis.z);geometry=row['ideal_neutral_elbows']['l'];projected=geometry.get('projected_forearm_cuirass',geometry['ideal_forearm_cuirass']);targets.append(((projected['inside_sample_count']>0,-projected['minimum_max_outward_plane_m'],0,0,0),p,T,M,cs,palm,vec(Q)))
    else:count('local_lower_analytic_refusal')
    continue
   try:C,r,u=d.solver._circle('l',S['l'],M['l'].translation)
   except ValueError as ex:row['LH_sphere_refusal']=str(ex)
   else:
    down=Vector((0,0,-1));v=(down-u*down.dot(u)).normalized();w=u.cross(v);class_counts={};best_front=[];floor_only=[];planes,_,_=closed_convex_surface(checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig))
    for phi in range(-180,180):
     E=C+r*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)));a=wrist_decomp('l',S['l'],E,M['l'].translation,M['l'].to_3x3(),d.solver.axes['l'],T.to_3x3().col[2]);a['elbow_flexion']=180-math.degrees((S['l']-E).angle(M['l'].translation-E));ellipse=(a['extension']/25)**2+(a['deviation_radial']/12)**2;physical=ellipse<=1 and abs(a['supination'])<=65;frontward=(E-S['l']).dot(F)>0
     if not frontward:continue
     line=containment_receipt([E.lerp(M['l'].translation,i/32) for i in range(33)],planes);outside=line['inside_sample_count']==0;original_failures=[name for name,(lo,hi) in d.solver.bounds['l'].items() if not lo<=a[name]<=hi];only_floors=bool(original_failures) and all((name=='supination' and a[name]<d.solver.bounds['l'][name][0]) or (name=='extension' and a[name]<d.solver.bounds['l'][name][0]) for name in original_failures);item={'phi_deg':phi,'E_world_m':vec(E),'wrist':a,'physical_wrist_ellipse':ellipse,'physical_wrist_passed':physical,'original_task_failures':original_failures,'only_LH_task_floors_failed':only_floors,'centreline_outside_closed_coat':outside,'minimum_centreline_max_outward_plane_m':line['minimum_max_outward_plane_m']}
     label='front_'+('outside' if outside else 'nested')+'_'+('physical_pass' if physical else 'physical_fail');class_counts[label]=class_counts.get(label,0)+1
     if physical and outside and only_floors:floor_only.append(item)
     best_front.append(item)
    best_front.sort(key=lambda item:(not item['centreline_outside_closed_coat'],max(0,item['physical_wrist_ellipse']-1,(abs(item['wrist']['supination'])-65)/65)));row['LH_front_physical_classification_counts']=class_counts;row['LH_front_outside_floor_only_examples']=floor_only[:4];row['LH_closest_front_poles']=best_front[:4]
   if not all(cs.values()):count('local_front_analytic_refusal');continue
   cs['l'].sort(key=lambda row:-(row[1]-S['l']).dot(F));axis=T.to_3x3().col[2];tip=Vector(p['tip']);Q=tip+axis*(-tip.z/axis.z)
   targets.append(((0,0,0,0,0),p,T,M,cs,palm,vec(Q)))
  count('local_front_immutable_seed:AD')
 if args.final_au:
  # Reconstruct the one independently mesh-clear RH branch. No search or
  # historical diagnostic rewrite: every complete candidate gate below runs.
  input_path=outdir/'diagnostic_AU_right_retracted_clear.json'
  row=json.loads(input_path.read_text());p=dict(row['params']);knees=body_pose(p,legs=True);T=d.tool_from_tip(p)
  G={s:Matrix.Rotation(math.radians(p['grip_turn_'+s+'_deg']),4,'Z')@d.G[s] for s in 'lr'};G['l'].translation.z-=p['slide_l'];M={s:T@G[s] for s in 'lr'}
  palm={s:(M[s].to_3x3()@d.solver.axes[s][2]).normalized().z for s in 'lr'}
  if palm['l']<=0 or palm['r']>=0:raise ValueError('Exact AU hand-role mismatch')
  cs={}
  for s,name in [('l','left_E_held_world'),('r','right_E_world')]:
   E=Vector(row[name]);S=(d.W@d.pb['upperarm_'+s].matrix).translation;a=wrist_decomp(s,S,E,M[s].translation,M[s].to_3x3(),d.solver.axes[s],T.to_3x3().col[2]);a['elbow_flexion']=180-math.degrees((S-E).angle(M[s].translation-E));ellipse=(a['extension']/25)**2+(a['deviation_radial']/12)**2
   cs[s]=[(0,E,a,ellipse,row['phi_deg'] if s=='r' else 0,0)]
  tip=Vector(p['tip']);axis=T.to_3x3().col[2];Q=tip+axis*(-tip.z/axis.z);targets=[((0,0,0,0,0),p,T,M,cs,palm,vec(Q))]
  count('exact_AU_retracted_clear_reconstruction')
 if args.neutral_only:
  count('read_only_neutral_elbow_geometry_targets:'+str(len(targets)));targets=[]
 targets.sort(key=lambda row:row[0]);groups={}
 for row in targets:groups.setdefault((row[1]['slide_l'],row[1]['yaw'],round((Vector(row[6])-toe).dot(front),3),row[1]['grip_turn_l_deg'],row[1]['grip_turn_r_deg']),[]).append(row)
 # One target from every actual octant/yaw family per round, best geometry first.
 distributed=[]
 for i in range(max((len(v) for v in groups.values()),default=0)):
  for k in sorted(groups,key=lambda k:groups[k][0][0]):
   if i<len(groups[k]):distributed.append(groups[k][i])
 targets=distributed;count('both_strict_analytic_targets:'+str(len(targets)))
 print('R34_SCREEN',json.dumps({'elapsed_s':time.monotonic()-clock,'targets':len(targets),'counts':counts}),flush=True)
 for score,p,T,M,cs,palm,Q in targets:
  if time.monotonic()-clock>58 or native_count>=64:break
  def spread(rows):
   chosen=[]
   for q in rows:
    if all(abs((q[4]-v[4]+180)%360-180)>=(3 if args.refine_equipment or args.local_target or args.front_left else 12) for v in chosen):chosen.append(q)
    if len(chosen)>=5:break
   return chosen
  # A single pole per family first prevents one octant spending the whole bake.
  for lc in spread(cs['l'])[:(5 if args.front_left else 1)]:
   if time.monotonic()-clock>58 or native_count>=64:break
   knees=body_pose(p,legs=True);d.solver.previous_applied_twist={}
   try:d.solver.apply('l',M['l'],lc[1])
   except ValueError:count('native_apply_l');continue
   count('native_group:turn='+str(p['turn'])+',lean='+str(p['lean'])+',forward='+str(p['forward'])+',drop='+str(p['drop'])+',pitch='+str(p['pitch'])+',slide='+str(p['slide_l']))
   native_count+=1;report=guard.audit(d.rig)
   if not side_ok(report,'l'):
    left_guard_refusals.append({'params':p,'left_E_world_m':vec(lc[1]),'left_guard_arm':report['arms']['l'],'failures':[f for f in report['failures'] if f.get('side') in (None,'l') or f.get('side','').endswith('_l')]})
    continue
   nesting=forearm_outside_cuirass('l')
   if not nesting['passed']:
    count('left_forearm_cuirass_nesting');forearm_nesting_refusals.append({'params':p,'E_world_m':vec(lc[1]),'guard_arm':report['arms']['l'],'nesting':nesting});forearm_nesting_refusals.sort(key=lambda row:row['nesting']['forearm_dominated_skin']['inside_sample_count']);forearm_nesting_refusals[:]=forearm_nesting_refusals[:8];continue
   lm=equipment('l');mesh_count+=1;good,joins=allowed_mesh(lm)
   if not good and not args.diagnostic_ar:
    count('left_equipment')
    if len(closest)<4 or total(lm)<total(closest[-1]['mesh']):
     P=(d.W@d.pb['pelvis'].matrix).translation;U=(d.W@d.pb['spine_03'].matrix).translation;serialized_frame=Matrix(report['moving_torso_frame_columns_left_back_up']);frame=[serialized_frame.col[i].copy() for i in range(3)];S=(d.W@d.pb['upperarm_l'].matrix).translation
     BF=Matrix.Rotation(math.radians(p['turn']),3,'Z')@front;BR=Matrix.Rotation(math.radians(p['turn']),3,'Z')@right
     relative={'shoulder_to_wrist_m':[float((M['l'].translation-S).dot(c)) for c in frame],'shoulder_to_elbow_m':[float((lc[1]-S).dot(c)) for c in frame],'pelvis_to_wrist_m':[float((M['l'].translation-P).dot(c)) for c in frame],'torso_inclination_deg':math.degrees(math.atan2(Vector(((U-P).x,(U-P).y,0)).length,(U-P).z)),'frame_order':'left/back/up','world_S_E_W_m':{'shoulder':vec(S),'elbow':vec(lc[1]),'wrist':vec(M['l'].translation)},'horizontal_anatomical_right_front_up':{n:[float((v-S).dot(BR)),float((v-S).dot(BF)),float((v-S).z)] for n,v in [('elbow',lc[1]),('wrist',M['l'].translation)]}}
     closest.append({'params':p,'mesh':lm,'guard_arm':report['arms']['l'],'analytic_elbow_world':vec(lc[1]),'centerline_signed_gap_m':lc[5],'torso_relative_geometry':relative,'actual_left_cuirass_face_details':{n:crossing_detail(n) for n in original_join}});closest.sort(key=lambda q:total(q['mesh']));closest[:]=closest[:4]
    continue
   left_interfaces=joins
   for rc in spread(cs['r']):
    if time.monotonic()-clock>58 or native_count>=64:break
    body_pose(p,legs=True);d.solver.previous_applied_twist={}
    try:d.solver.apply('l',M['l'],lc[1]);d.solver.apply('r',M['r'],rc[1])
    except ValueError:count('native_apply_r');continue
    native_count+=1;d.shovel.matrix_world=T;bpy.context.view_layer.update();report=guard.audit(d.rig)
    if not side_ok(report,'r'):
     if len(right_guard_refusals)<8:right_guard_refusals.append({'params':p,'left_E_world_m':vec(lc[1]),'right_E_world_m':vec(rc[1]),'left_equipment':lm,'left_interfaces':joins,'right_arm':report['arms']['r'],'failures':report['failures']})
     continue
    if not report['passed']:raise RuntimeError('Left guard changed after right solve')
    nesting={s:forearm_outside_cuirass(s) for s in 'lr'}
    if args.diagnostic_ar:
     mesh={**equipment('l'),**equipment('r')};gaze=d.look_at({**p,'tip':Vector(p['tip'])},T);report=guard.check(d.rig)
     receipt={'schema':'hoplite_r34_AR_guarded_mesh_RED_diagnostic/1','status':'MESH_RED_DIAGNOSTIC_ONLY_NOT_A_CANDIDATE','scope':'Parent-authorized visual diagnostic. Both full native joint guards pass. LH new skin crossing remains a mandatory refusal; no acceptance, current candidate or v3 proposal.','params':p,'source':{'path':SOURCE.relative_to(REPO).as_posix(),'sha256':SOURCE_SHA},'key':{'path':KEY.relative_to(REPO).as_posix(),'sha256':sha(KEY)},'case':{'path':case_path.relative_to(REPO).as_posix(),'sha256':case_sha},'guard':report,'policy_receipt':guard.policy_receipt(),'elbow_guides_world':{'l':vec(lc[1]),'r':vec(rc[1])},'world_palm_normal_z':palm,'combined_skin_sleeve_pairs':mesh,'left_cuirass_faces':{n:crossing_detail(n) for n in original_join},'forearm_cuirass_closed_hull_geometry':nesting,'complete_hand_errors':{s:checks.matrix_error(d.W@d.pb['hand_'+s].matrix,M[s]) for s in 'lr'},'feet_errors':{s:checks.matrix_error(d.W@d.pb['foot_'+s].matrix,d.foot_M[s]) for s in 'lr'},'knees_deg':knees,'gaze_error_deg':gaze,'basis':{n:mat(d.pb[n].matrix_basis) for n in d.BASE},'shovel_world':mat(T),'shield_world':mat(d.shield.matrix_world),'before_fit_source_fist_proof':before_fit_source_fist_proof}
     file=outdir/'diagnostic_AR_both_native_guarded.blend'
     if file.exists():raise ValueError('Fresh AR diagnostic only')
     for obj in (d.rig,d.shovel,d.soil,d.shield):obj.animation_data_clear()
     d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True);receipt.update(scene=file.relative_to(REPO).as_posix(),sha256=sha(file));(outdir/'diagnostic_AR_both_native_guarded.json').write_text(json.dumps(receipt,indent=2)+'\n');diagnostic_saved={'scene':receipt['scene'],'sha256':receipt['sha256'],'status':receipt['status']};break
    if not all(row['passed'] for row in nesting.values()):count('combined_forearm_cuirass_nesting');continue
    mesh={**equipment('l'),**equipment('r')};mesh_count+=2;good,joins=allowed_mesh(mesh)
    if not good:
     count('combined_equipment')
     row={'params':p,'elbow_guides_world':{'l':vec(lc[1]),'r':vec(rc[1])},'guard':report,'all_four_combined_mesh_pairs':mesh,'left_canonical_interfaces_before_RH':left_interfaces,'shovel_world':mat(T),'complete_target_hand_matrices_world':{s:mat(M[s]) for s in 'lr'},'knees_deg':knees,'right_pair_contact_count':total({k:v for k,v in mesh.items() if k.startswith('r_')}),'actual_left_cuirass_face_details':{n:crossing_detail(n) for n in original_join}}
     complete_equipment_refusals.append(row);complete_equipment_refusals.sort(key=lambda q:(q['actual_left_cuirass_face_details']['Male_Peasant_Arms']['new_face_count'],q['right_pair_contact_count']));complete_equipment_refusals[:]=complete_equipment_refusals[:8]
     continue
    # Same actual blade/boot helpers as the independent inspector, no pose edits.
    from inspect_initial import blade_surface,blade_leg_geometry,target_geometry,wood,CAL
    blade=blade_surface();boot=blade_leg_geometry(blade);aim=target_geometry(blade,case,0)
    if any(any(q[test]['narrow_phase'][n] for n in ('crossing','coplanar_overlap','touching','degenerate')) or q['blade_samples_inside_left_hull']['inside_sample_count'] or q['left_samples_inside_blade_hull']['inside_sample_count'] for q in boot['pairs'].values() for test in ('actual_triangle_test','conservative_blade_left_hull_triangle_test')):count('blade_boot_leg');continue
    if not aim['shaft_axis_ground_ray']['inside_declared_rectangle'] or not aim['actual_cutting_edge_midpoint_ground_ray']['inside_declared_rectangle']:count('actual_blade_aim');continue
    if not aim['rigid_roll_within_case_max'] or not aim['actual_blade_clear_of_ground']:count('actual_blade_roll_or_ground');continue
    shaft=wood.shaft_body_geometry(json.loads(CAL.read_bytes()))
    if any(shaft['shaft_cuirass_actual_triangle_test']['narrow_phase'][n] for n in ('crossing','coplanar_overlap','touching','degenerate')) or shaft['closed_hull_inside_sample_count']:count('shaft_cuirass');continue
    near_haft=shaft['minimum_working_octagon_surface_gap_m']<=case['review_targets']['haft_near_working_torso_surface_max_m']+2e-5
    # Match the unchanged case and independent inspector: near-haft distance
    # is a disclosed review preference, while physical/nesting gates refuse.
    # The previous overstrict selector and its exact refusal remain archived.
    if not near_haft:count('near_body_haft_review_preference_missed')
    gaze=d.look_at({**p,'tip':Vector(p['tip'])},T);report=guard.check(d.rig)
    candidate={'schema':'hoplite_r34_initial_fit/1','status':'PROPOSED_ONE_INITIAL_POSE_PENDING_REOPEN_AND_AUTHOR_REVIEW','scope':'ONE initial working hold only. Frozen native upper-body guard, source-only LH skin interfaces, other3combinedpairs zero; LH cloth is reported for native pixel review. No motion, author approval or game install.','params':p,'source':{'path':SOURCE.relative_to(REPO).as_posix(),'sha256':SOURCE_SHA},'key':{'path':KEY.relative_to(REPO).as_posix(),'sha256':sha(KEY)},'guard':report,'policy_receipt':guard.policy_receipt(),'gaze_error_deg':gaze,'elbow_guides_world':{'l':vec(lc[1]),'r':vec(rc[1])},'world_palm_normal_z':palm,'left_axial_offset_m':p['slide_l'],'LH_nominal_station_m':.78-p['slide_l'],'complete_hand_errors':{s:checks.matrix_error(d.W@d.pb['hand_'+s].matrix,M[s]) for s in 'lr'},'feet_errors':{s:checks.matrix_error(d.W@d.pb['foot_'+s].matrix,d.foot_M[s]) for s in 'lr'},'knees_deg':knees,'combined_skin_sleeve_pairs':mesh,'all_four_combined_pairs_zero':total(mesh)==0,'left_cuirass_source_interface_report':joins,'blade_boot_leg':boot,'target_geometry':aim,'basis':{n:mat(d.pb[n].matrix_basis) for n in d.BASE},'shovel_world':mat(T),'shield_world':mat(d.shield.matrix_world)}
    candidate['actual_shaft_body_geometry']=shaft
    candidate['review_preferences']={'near_body_haft_preference_met':near_haft,'haft_gap_limit_m':case['review_targets']['haft_near_working_torso_surface_max_m'],'measured_minimum_working_haft_gap_m':shaft['minimum_working_octagon_surface_gap_m'],'interpretation':'Review preference only, unchanged case and independent inspector. A missed preference is not author acceptance or a completed near-body goal.'}
    if nesting:candidate['forearm_cuirass_closed_hull_geometry']=nesting
    final_G={s:Matrix.Rotation(math.radians(p['grip_turn_'+s+'_deg']),4,'Z')@d.G[s] for s in 'lr'};final_G['l'].translation.z-=p['slide_l']
    candidate.update(case={'path':case_path.relative_to(REPO).as_posix(),'sha256':case_sha},before_fit_source_fist_proof=before_fit_source_fist_proof,wood_45deg_symmetry=wood_symmetry,declared_complete_contact_matrices_tool_local={s:mat(final_G[s]) for s in 'lr'},legacy_original_full_matrix_differences_report_only={s:checks.matrix_error(final_G[s],d.G[s]) for s in 'lr'})
    basis={n:d.pb[n].matrix_basis.copy() for n in d.BASE}
    for obj in (d.rig,d.shovel,d.soil,d.shield):obj.animation_data_clear()
    for n,B in basis.items():d.pb[n].matrix_basis=B
    d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0
    file=outdir/(candidate_stem+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True);candidate.update(scene=file.relative_to(REPO).as_posix(),sha256=sha(file));(outdir/(candidate_stem+'.json')).write_text(json.dumps(candidate,indent=2)+'\n');winner=candidate;break
   if winner or diagnostic_saved:break
  if winner or diagnostic_saved:break
 summary={'schema':'hoplite_r34_initial_fit_summary/1','passed':winner is not None,'elapsed_s':time.monotonic()-clock,'counts':counts,'native_trials':native_count,'actual_side_mesh_trials':mesh_count,'scope':'Bounded one-pose reset from immutable p14; original plus frozen neutral wrist gate, native upper-body guard and actual equipment checks. Original R31 skin refusal/left-cloth report-only rule restored; prior overstrict cloth receipts preserved. No animation, independent hand/finger/rest or cap edits.','mesh_rule_reference':{'path':(H.parent/'dig_pose_r31/reference/inspect_static_pair.py').relative_to(REPO).as_posix(),'sha256':sha(H.parent/'dig_pose_r31/reference/inspect_static_pair.py')},'guard_policy_receipt':guard.policy_receipt(),'source_strict_diagnostic':original_strict,'source_sha256_unchanged':sha(SOURCE)==SOURCE_SHA,'closest_actual_left_mesh_rejections':closest,'candidate':None if winner is None else {'scene':winner['scene'],'sha256':winner['sha256'],'params':winner['params'],'elbow_guides_world':winner['elbow_guides_world'],'guard_arms':winner['guard']['arms']},'limitations':['Analytic reach and wrist screen are not acceptance. All actual guard checks apply to native saved pose.','Native mesh scope uses existing distal selector; original3LH skin faces only, LHcloth interfaces reported for native pixel review, other3combinedpairs zero.','No universal-zero cloth, pixel quality or human approval is inferred.']}
 summary.update(case={'path':case_path.relative_to(REPO).as_posix(),'sha256':case_sha},before_fit_source_fist_proof=before_fit_source_fist_proof,wood_45deg_symmetry=wood_symmetry,tested_LH_RH_grip_turn_pairs_deg=[[m[0],m[1]] for m in modes],legacy_single_LH_orbit_role_transition_diagnostic=role_transition,closest_LH_wrist_refusals_with_RH_poles=analytic_refusals,upright_body_measurements=body_tilts,closest_exact_reach_refusals=reach_refusals,right_guard_refusals_after_clear_left=right_guard_refusals,complete_guarded_equipment_refusals=complete_equipment_refusals,actual_source_channel_stations_m=source_channel_station,trial_LH_axial_offsets_m=sorted({t[3] for t in trial_tools}),calibration={'path':calibration_path.relative_to(REPO).as_posix(),'sha256':sha(calibration_path)},matrix_serialization_note={'path':(H/'out/matrix_serialization_note.json').relative_to(REPO).as_posix(),'sha256':sha(H/'out/matrix_serialization_note.json'),'correction':'Guard matrix is stored row-major despite legacy field name. Relative diagnostics use the matrix COLUMNS as axes; native guard and acceptance unchanged. Earlier relative-coordinate triples remain frozen and are misleading; world and horizontal anatomical fields remain valid.'})
 summary['forearm_cuirass_closed_hull_refusals']=forearm_nesting_refusals;summary['untouched_p14_forearm_containment_reference']=source_forearm_reference;summary['exact_AD_front_branch_readonly_classification']=front_branch_classification;summary['left_native_guard_refusals']=left_guard_refusals
 if winner:summary['review_preferences']=winner['review_preferences']
 if diagnostic_saved:summary['MESH_RED_diagnostic_saved_not_candidate']=diagnostic_saved
 summary_path=outdir/('unbanked_old_taskfloor_diagnostic.json' if args.legacy_case else 'neutral_elbow_lower_hold.json' if args.neutral_only else 'fit_summary_v'+str(args.output_version)+'.json')
 summary_path.write_text(json.dumps(summary,indent=2)+'\n');print('R34_FIT_DONE',json.dumps({k:summary[k] for k in ('passed','elapsed_s','counts','native_trials','actual_side_mesh_trials','candidate')}),flush=True)
 if sha(SOURCE)!=SOURCE_SHA or sha(REJECTED)!=REJECTED_SHA or sha(case_path)!=case_sha:raise RuntimeError('Historical source or frozen case changed')
def right_circle_probe():
 """Exact independent seed; enumerate the whole RH circle, no scene saved."""
 from guard_upper_body import NativeGuard
 guard=NativeGuard(bpy.data.objects['Shared_Humanoid_CC0_Rig'],K)
 import build_cycle as d
 import validate_cycle as checks
 clock=time.monotonic();input_file=H/'out/analytic_clearance_probe.json';data=json.loads(input_file.read_text());seed=data['native_trials'][0];p=seed['params'];knees=d.body(p,legs=True);T=d.tool_from_tip(p);G={s:d.G[s].copy() for s in 'lr'};G['l'].translation.z-=p['slide_l'];M={s:T@G[s] for s in 'lr'};S=(d.W@d.pb['upperarm_r'].matrix).translation;C,r,u=d.solver._circle('r',S,M['r'].translation);down=Vector((0,0,-1));v=(down-u*down.dot(u)).normalized();w=u.cross(v);rows=[];counts={};left_E=Vector(seed['E_world_m']['l'])
 def count(n):counts[n]=counts.get(n,0)+1
 def equipment(s):
  arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
  return {s+'_'+n:checks.overlap_report(arm,checks.evaluated_triangles([name],d.rig))['narrow_phase'] for n,name in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]}
 d.solver.previous_applied_twist={};d.solver.apply('l',M['l'],left_E);left_native=guard.audit(d.rig)['arms']['l'];left_mesh=equipment('l')
 for j in range(1440):
  phi=-180+j*.25;E=C+r*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)));a=wrist_decomp('r',S,E,M['r'].translation,M['r'].to_3x3(),d.solver.axes['r'],T.to_3x3().col[2]);a['elbow_flexion']=180-math.degrees((S-E).angle(M['r'].translation-E));ellipse=(a['extension']/25)**2+(a['deviation_radial']/12)**2
  if any(not lo<=a[n]<=hi for n,(lo,hi) in d.solver.bounds['r'].items()) or abs(a['supination'])>65 or ellipse>1:continue
  d.body(p,legs=True);d.solver.previous_applied_twist={}
  try:d.solver.apply('l',M['l'],left_E);d.solver.apply('r',M['r'],E)
  except ValueError:count('native_apply');continue
  d.shovel.matrix_world=T;report=guard.audit(d.rig);R=report['arms']['r'];row={'phi_deg':phi,'E_world_m':vec(E),'wrist':R['wrist'],'wrist_ellipse':R['wrist_ellipse'],'native_lowerarm_axial_deg':R['native_lowerarm_axial_deg'],'native_hand_axial_deg':R['native_hand_axial_deg'],'humerus_elevation_deg':R['humerus_elevation_from_torso_down_deg'],'humerus_roll_deg':R['humerus_neutral_transported_roll_deg'],'failures':report['failures'],'strict_native_passed':report['passed']}
  for f in report['failures']:count(f['side']+':'+f['check'])
  if report['passed']:row['right_equipment']=equipment('r')
  rows.append(row)
  if time.monotonic()-clock>50:count('budget');break
 out=H/'out/right_circle_probe.json';report={'schema':'hoplite_r34_exact_seed_right_circle/1','scope':'Whole RH elbow circle sampled at .25 degrees on exact independent positive-LH-gap seed. Native original plus strict guard; no fit, saved scene, cap change or acceptance.','input':{'path':input_file.relative_to(REPO).as_posix(),'sha256':sha(input_file)},'params':p,'knees_deg':knees,'left_E_world_m':vec(left_E),'left_native_guard_arm':left_native,'actual_left_skin_sleeve_pairs':left_mesh,'elapsed_s':time.monotonic()-clock,'sample_resolution_deg':.25,'analytic_and_applied_RH_poles':len(rows),'counts':counts,'native_passes':sum(q['strict_native_passed'] for q in rows),'right_humeral_roll_range_deg':[min(q['humerus_roll_deg'] for q in rows),max(q['humerus_roll_deg'] for q in rows)] if rows else None,'best_native_right_poles':sorted(rows,key=lambda q:abs(q['humerus_roll_deg']))[:8],'policy_receipt':guard.policy_receipt(),'scene_saved':False,'source_unchanged':sha(SOURCE)==SOURCE_SHA};out.write_text(json.dumps(report,indent=2)+'\n');print('R34_RIGHT_CIRCLE',json.dumps({k:report[k] for k in ('elapsed_s','analytic_and_applied_RH_poles','counts','native_passes','right_humeral_roll_range_deg','actual_left_skin_sleeve_pairs')}),flush=True)
def save_diagnostic_v4():
 """Root-requested joint-safe but mesh-RED closer hold; never a candidate."""
 from guard_upper_body import NativeGuard
 guard=NativeGuard(bpy.data.objects['Shared_Humanoid_CC0_Rig'],K)
 import build_cycle as d
 import validate_cycle as checks
 file=H/'out/diagnostic_v4.blend';out=H/'out/diagnostic_v4.json'
 if file.exists() or out.exists():raise ValueError('Fresh diagnostic outputs only')
 inputs=[H/'out/fit_summary_v2_failed_K_highpitch.json',H/'out/fit_summary_v2_failed_J_sourcebody.json']
 seeds=[(path,row) for path in inputs for row in json.loads(path.read_bytes())['closest_actual_left_mesh_rejections']]
 trials=[];winner=None;clock=time.monotonic()
 for input_file,seed in seeds:
  p=seed['params'];left_E=Vector(seed['guard_arm']['E_world_m']);knees=d.body(p,legs=True);T=d.tool_from_tip(p);G={s:d.G[s].copy() for s in 'lr'};G['l']=Matrix.Rotation(math.radians(p.get('grip_turn_l_deg',0)),4,'Z')@G['l'];G['l'].translation.z-=p['slide_l'];M={s:T@G[s] for s in 'lr'};S=(d.W@d.pb['upperarm_r'].matrix).translation.copy();C,r,u=d.solver._circle('r',S,M['r'].translation);down=Vector((0,0,-1));v=(down-u*down.dot(u)).normalized();w=u.cross(v)
  for phi in range(-180,180):
   E=C+r*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)));a=wrist_decomp('r',S,E,M['r'].translation,M['r'].to_3x3(),d.solver.axes['r'],T.to_3x3().col[2]);a['elbow_flexion']=180-math.degrees((S-E).angle(M['r'].translation-E));ellipse=(a['extension']/25)**2+(a['deviation_radial']/12)**2
   if any(not lo<=a[n]<=hi for n,(lo,hi) in d.solver.bounds['r'].items()) or abs(a['supination'])>65 or ellipse>1:continue
   d.body(p,legs=True);d.solver.previous_applied_twist={}
   try:d.solver.apply('l',M['l'],left_E);d.solver.apply('r',M['r'],E)
   except ValueError:continue
   d.shovel.matrix_world=T;native=guard.audit(d.rig)
   trials.append({'input':input_file.relative_to(REPO).as_posix(),'RH_phi_deg':phi,'guard_passed':native['passed'],'failures':native['failures']})
   if native['passed']:winner=(p,left_E,E,T,M,native,knees,input_file,seed);break
   if time.monotonic()-clock>25:break
  if winner or time.monotonic()-clock>25:break
 if not winner:
  (H/'out/diagnostic_v4_not_saved.json').write_text(json.dumps({'status':'NO_JOINT_SAFE_DIAGNOSTIC_FOUND','trials':trials},indent=2)+'\n');print('R34_DIAGNOSTIC_V4_NO_GUARD_PASS',len(trials),flush=True);return
 p,left_E,E,T,M,native,knees,input_file,seed=winner;gaze=d.look_at({**p,'tip':Vector(p['tip'])},T);native=guard.check(d.rig);mesh={}
 for s in 'lr':
  arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
  for n,obj in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]:mesh[s+'_'+n]=checks.overlap_report(arm,checks.evaluated_triangles([obj],d.rig))['narrow_phase']
 from inspect_initial import wood,CAL,blade_surface,target_geometry
 shaft=wood.shaft_body_geometry(json.loads(CAL.read_bytes()));aim=target_geometry(blade_surface(),json.loads((H/'case.json').read_bytes()),0)
 report={'schema':'hoplite_r34_mesh_RED_visual_diagnostic/1','status':'MESH_RED_DIAGNOSTIC_ONLY_NOT_ACTIVE_CANDIDATE','scope':'Root-requested ONE closer-hold diagnostic for pixels. Both native joint guards pass, but new skin/cuirass contacts refuse acceptance. No animation, source write or installation.','params':p,'source':{'path':SOURCE.relative_to(REPO).as_posix(),'sha256':SOURCE_SHA},'input':{'path':input_file.relative_to(REPO).as_posix(),'sha256':sha(input_file)},'guard':native,'policy_receipt':guard.policy_receipt(),'gaze_error_deg':gaze,'knees_deg':knees,'elbow_guides_world':{'l':vec(left_E),'r':vec(E)},'combined_skin_sleeve_pairs':mesh,'actual_left_mesh_face_facts':seed['actual_left_cuirass_face_details'],'shaft_body_geometry':shaft,'target_geometry':aim,'basis':{n:mat(d.pb[n].matrix_basis) for n in d.BASE},'shovel_world':mat(T),'shield_world':mat(d.shield.matrix_world),'right_guard_trials':trials}
 basis={n:d.pb[n].matrix_basis.copy() for n in d.BASE}
 for obj in (d.rig,d.shovel,d.soil,d.shield):obj.animation_data_clear()
 for n,B in basis.items():d.pb[n].matrix_basis=B
 d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True);report.update(scene=file.relative_to(REPO).as_posix(),sha256=sha(file),source_sha256_unchanged=sha(SOURCE)==SOURCE_SHA);out.write_text(json.dumps(report,indent=2)+'\n');print('R34_DIAGNOSTIC_V4',json.dumps({k:report[k] for k in ('status','scene','sha256','params','gaze_error_deg','combined_skin_sleeve_pairs')}),flush=True)

def save_diagnostic_v3():
 """Requested explicitly by root: mesh-RED static scene for native pixels."""
 from guard_upper_body import NativeGuard
 guard=NativeGuard(bpy.data.objects['Shared_Humanoid_CC0_Rig'],K)
 import build_cycle as d
 import validate_cycle as checks
 input_file=H/'out/analytic_clearance_probe_v3.json';data=json.loads(input_file.read_text());expected={'l':Vector((-.06635016202926636,-.22354355454444885,.8951780200004578)),'r':Vector((-.4311307370662689,.0704587772488594,1.1909438371658325))};seed=next(q for q in data['native_trials'] if q['native_guard']['passed'] and all((Vector(q['E_world_m'][s])-expected[s]).length<1e-5 for s in 'lr'));p=seed['params'];file=H/'out/diagnostic_v3.blend';out=H/'out/diagnostic_v3.json'
 if file.exists() or out.exists():raise ValueError('Fresh diagnostic outputs only')
 knees=d.body(p,legs=True);T=d.tool_from_tip(p);G={s:d.G[s].copy() for s in 'lr'};G['l'].translation.z-=p['slide_l'];M={s:T@G[s] for s in 'lr'};d.solver.previous_applied_twist={}
 for s in 'lr':d.solver.apply(s,M[s],expected[s])
 d.shovel.matrix_world=T;gaze=d.look_at({**p,'tip':Vector(p['tip'])},T);native=guard.check(d.rig);mesh={}
 for s in 'lr':
  arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
  for n,obj in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]:mesh[s+'_'+n]=checks.overlap_report(arm,checks.evaluated_triangles([obj],d.rig))['narrow_phase']
 if not mesh['l_cuirass']['crossing']:raise ValueError('Expected mesh-RED diagnostic did not reproduce')
 report={'schema':'hoplite_r34_mesh_RED_visual_diagnostic/1','status':'MESH_RED_DIAGNOSTIC_ONLY_NOT_ACTIVE_CANDIDATE','scope':'Explicitly requested saved ONE static view diagnostic. Frozen native upper-body guard passes; new left skin/sleeve versus cuirass crossings remain and refuse acceptance. No animation, source write, export or installation.','params':p,'source':{'path':SOURCE.relative_to(REPO).as_posix(),'sha256':SOURCE_SHA},'input':{'path':input_file.relative_to(REPO).as_posix(),'sha256':sha(input_file)},'guard':native,'policy_receipt':guard.policy_receipt(),'gaze_error_deg':gaze,'knees_deg':knees,'elbow_guides_world':{s:vec(expected[s]) for s in 'lr'},'combined_skin_sleeve_pairs':mesh,'full_hand_errors':{s:checks.matrix_error(d.W@d.pb['hand_'+s].matrix,M[s]) for s in 'lr'},'feet_errors':{s:checks.matrix_error(d.W@d.pb['foot_'+s].matrix,d.foot_M[s]) for s in 'lr'},'basis':{n:mat(d.pb[n].matrix_basis) for n in d.BASE},'shovel_world':mat(T),'shield_world':mat(d.shield.matrix_world)}
 basis={n:d.pb[n].matrix_basis.copy() for n in d.BASE}
 for obj in (d.rig,d.shovel,d.soil,d.shield):obj.animation_data_clear()
 for n,B in basis.items():d.pb[n].matrix_basis=B
 d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True);report.update(scene=file.relative_to(REPO).as_posix(),sha256=sha(file),source_sha256_unchanged=sha(SOURCE)==SOURCE_SHA);out.write_text(json.dumps(report,indent=2)+'\n');print('R34_DIAGNOSTIC_V3',json.dumps({k:report[k] for k in ('status','scene','sha256','gaze_error_deg','combined_skin_sleeve_pairs')}),flush=True)
ap=argparse.ArgumentParser();ap.add_argument('--measure-only',action='store_true');ap.add_argument('--fit',action='store_true');ap.add_argument('--refine-equipment',action='store_true');ap.add_argument('--local-target',action='store_true');ap.add_argument('--front-left',action='store_true');ap.add_argument('--chest-twist',action='store_true');ap.add_argument('--lower-hold',action='store_true');ap.add_argument('--neutral-only',action='store_true');ap.add_argument('--unbanked',action='store_true');ap.add_argument('--exact-banked',action='store_true');ap.add_argument('--sole-roll-refine',action='store_true');ap.add_argument('--independent-seed',action='store_true');ap.add_argument('--parent-pitch',action='store_true');ap.add_argument('--positive-pitch',action='store_true');ap.add_argument('--skin-refine',action='store_true');ap.add_argument('--leg-skin-refine',action='store_true');ap.add_argument('--diagnostic-ar',action='store_true');ap.add_argument('--ar-front',action='store_true');ap.add_argument('--ar-girdle',action='store_true');ap.add_argument('--ar-best-narrow',action='store_true');ap.add_argument('--legacy-case',action='store_true');ap.add_argument('--working-floor',action='store_true');ap.add_argument('--output-version',type=int,default=2);ap.add_argument('--sidebend',action='store_true');ap.add_argument('--right-circle',action='store_true');ap.add_argument('--save-diagnostic-v3',action='store_true');ap.add_argument('--save-diagnostic-v4',action='store_true');ap.add_argument('--final-au',action='store_true');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if args.save_diagnostic_v4:
 save_diagnostic_v4();raise SystemExit(0)
if args.save_diagnostic_v3:
 save_diagnostic_v3();raise SystemExit(0)
if args.right_circle:
 right_circle_probe();raise SystemExit(0)
if args.fit:
 fit_initial();raise SystemExit(0)
if not args.measure_only:raise ValueError('Select --measure-only or --fit')
rows={'p14':measures('original approved calibration')};bpy.ops.wm.open_mainfile(filepath=str(REJECTED));rows['r33']=measures('author rejected; diagnostic comparison only')
comparison={'clavicle_delta_from_p14_deg':{s:angle(Matrix(rows['p14']['arms'][s]['clavicle_basis']),Matrix(rows['r33']['arms'][s]['clavicle_basis'])) for s in 'lr'},'tool_rotation_delta_from_p14_deg':angle(Matrix(rows['p14']['tool']['world']),Matrix(rows['r33']['tool']['world']))}
report={'scope':'Read-only original p14 versus rejected R33 source geometry. No candidate, guard relaxation, station carryover, target selection or fit. Original p14 full hand matrices and source fingers are calibration; R33 midpoint/broad roll/shoulder choices are rejected. Root supplies anatomical target and stricter candidate guard separately.','source':{'path':SOURCE.relative_to(REPO).as_posix(),'sha256':SOURCE_SHA},'rejected':{'path':REJECTED.relative_to(REPO).as_posix(),'sha256':REJECTED_SHA},'key':{'path':KEY.relative_to(REPO).as_posix(),'sha256':sha(KEY)},'nominal_source_calibrated_stations_m':{'r':.06,'l':.78},'r33_nominal_stations_m':{'r':.06,'l':.525},'poses':rows,'comparison':comparison,'limitations':['Ankle separation supplies a geometric rightward witness, not the final root-approved human stance axes.','Axis-ground intersection is a direction diagnostic and does not imply a shovel or motion target.','Original solver bounds and passes do not establish stricter R34 wrist/shoulder acceptance or author quality.']}
H.joinpath('out').mkdir(exist_ok=True);out=H/'out/source_comparison.json';out.write_text(json.dumps(report,indent=2)+'\n');print('R34_SOURCE_MEASURES',json.dumps({'out':out.relative_to(REPO).as_posix(),'source':{'tool':rows['p14']['tool'],'arms':{s:{n:rows['p14']['arms'][s][n] for n in ('shoulder','elbow','wrist','supination','extension','deviation_radial','palm_up','elbow_flexion_deg')} for s in 'lr'},'feet':rows['p14']['feet']},'comparison':comparison}),flush=True)
if sha(SOURCE)!=SOURCE_SHA or sha(REJECTED)!=REJECTED_SHA:raise RuntimeError('Source evidence changed')
