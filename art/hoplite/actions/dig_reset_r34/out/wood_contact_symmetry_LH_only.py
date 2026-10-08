"""Read-only original wood/grip symmetry proof; no fitting, calibration or saves.

Safe to import. verify_wood_45_symmetry(shovel) -> report or ValueError.
derive_contact(source_G, side, slide=0, turn_deg=0) -> explicit complete matrix.
role_witnesses(T, contacts, axes, surface_normals) -> physical palm diagnostics.
"""
import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent.parent;REPO=H.parents[3]
SOURCE=H.parent/'dig_r20/out/key/p14.blend';KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json';CAL=H.parent/'dig_grip_r14/surface_calibration.json';CASE=H/'case.json'
SOURCE_SHA='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4';KEY_SHA='ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6';CASE_SHA='37707306742c061966f3a8b3d1fb5c08a834cfab89e46473422aada51d84c23f'
TOLERANCE=2e-6

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.resolve().relative_to(REPO).as_posix(),'sha256':sha(p)}
def mat(m):return [[float(x) for x in r] for r in m]
def derive_contact(source_G,side,slide=0.0,turn_deg=0.0):
 if side not in ('l','r') or not all(math.isfinite(float(x)) for x in (slide,turn_deg)):raise ValueError('Explicit finite contact declaration required')
 if side=='r' and (slide!=0 or turn_deg!=0):raise ValueError('RH full original contact remains fixed')
 if side=='l' and (turn_deg not in (-45,0,45) or not 0<=slide<=.18):raise ValueError('Only declared static LH-45/0/+45 orbit and0..18cm axial offset')
 M=Matrix.Rotation(math.radians(turn_deg),4,'Z')@Matrix(source_G);M.translation.z-=slide;return M

def verify_wood_45_symmetry(shovel,turn_deg=45):
 if turn_deg not in (-45,45):raise ValueError('Only the declared signed45degree wood symmetry')
 if shovel.type!='MESH' or len(shovel.data.vertices)!=44:raise ValueError('Original nonempty44vertex shovel required')
 V=[v.co.copy() for v in shovel.data.vertices[:16]];R=Matrix.Rotation(math.radians(turn_deg),3,'Z');mapping={};errors=[]
 for i,P in enumerate(V):
  error,j=min(((R@P-Q).length,j) for j,Q in enumerate(V));mapping[i]=j;errors.append(error)
 if len(set(mapping.values()))!=16 or max(errors)>TOLERANCE:raise ValueError('Wood45degree vertex symmetry not exact')
 faces=[p for p in shovel.data.polygons if all(i<16 for i in p.vertices)]
 if not faces or set(i for p in faces for i in p.vertices)!=set(range(16)):raise ValueError('Incomplete actual wooden surface selection')
 face_lookup={(frozenset(p.vertices),p.material_index) for p in faces}
 mapped_equal=all((frozenset(mapping[i] for i in p.vertices),p.material_index) in face_lookup for p in faces)
 if not mapped_equal:raise ValueError('Rotated wooden surface topology/material differs')
 zs=sorted(set(round(P.z,6) for P in V));radii=[math.hypot(P.x,P.y) for P in V]
 if len(zs)!=2 or any(sum(abs(P.z-z)<TOLERANCE for P in V)!=8 for z in zs):raise ValueError('Wood must be actual matching two octagonal rings')
 return {'passed':True,'orbital_angle_deg':turn_deg,'maximum_vertex_bijection_error_m':max(errors),'numeric_tolerance_m':TOLERANCE,'vertex_bijection':mapping,'wood_vertex_count':16,'wood_surface_polygon_count':len(faces),'wood_materials':[{'index':i,'name':shovel.data.materials[i].name} for i in sorted({p.material_index for p in faces})],'surface_topology_and_material_invariant':mapped_equal,'wood_axis_station_bounds_m':[min(P.z for P in V),max(P.z for P in V)],'vertex_radius_bounds_m':[min(radii),max(radii)],'coverage':'Actual entire original extruded wooden octagon, including endcaps. Blade/metal are not rotationally symmetric; this turns only the whole LH grip around a stationary tool.'}

def role_witnesses(T,contacts,axes,surface_normals):
 rows={}
 for s in 'lr':
  Rh=(T@contacts[s]).to_3x3();n=(Rh@axes[s][2]).normalized();actual=(Rh@Vector(surface_normals[s])).normalized()
  rows[s]={'anatomical_palm_normal_world':list(n),'anatomical_palm_world_z':n.z,'calibrated_surface_palm_normal_world':list(actual),'calibrated_surface_palm_world_z':actual.z,'required_role':'underhand' if s=='l' else 'overhand','role_sign_passed':n.z>0 and actual.z>0 if s=='l' else n.z<0 and actual.z<0}
 return {'hands':rows,'passed':all(q['role_sign_passed'] for q in rows.values()),'scope':'World-up/down palm witnesses on the actual tool/grip orientation. Candidate must recompute; source-role pass is not a pose approval.'}

def main():
 if Path(bpy.data.filepath).resolve()!=SOURCE.resolve():raise ValueError('Read untouched original p14 only')
 for p,h in ((SOURCE,SOURCE_SHA),(KEY,KEY_SHA),(CASE,CASE_SHA)):
  if sha(p)!=h:raise ValueError('Pinned source/key/predeclared case changed')
 sys.path.insert(0,str(H/'reference'));from guard_upper_body import NativeGuard
 K=json.loads(KEY.read_text(encoding='utf-8'));cal=json.loads(CAL.read_text(encoding='utf-8'));case=json.loads(CASE.read_text(encoding='utf-8'));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard=NativeGuard(rig,K)
 sys.path.insert(0,str(H.parent/'dig_arm_push_r26'));from arm_solver import hand_axes
 shovel=bpy.data.objects['B3_Shovel'];sym=verify_wood_45_symmetry(shovel);inverse_sym=verify_wood_45_symmetry(shovel,-45);axes={s:hand_axes(rig,s) for s in 'lr'};normals={s:cal[s]['normal_hand_local'] for s in 'lr'};T=Matrix(K['shovel']);G={s:Matrix(K['hand_rel'][s]) for s in 'lr'}
 # Strict hand/finger-dominated evaluated source surface proxy. Entire finger
 # basis/rest preservation is independent; wrist-blended skin remains candidate QA.
 arms=bpy.data.objects['Male_Peasant_Arms'];ids={gg.index for gg in arms.vertex_groups if gg.name=='hand_l' or (gg.name.endswith('_l') and gg.name.startswith(('thumb','index','middle','ring','pinky')))};eo=arms.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();points=[]
 try:
  center=(G['l']@Matrix(cal['l']['channel_hand_local'])).translation
  for v in me.vertices:
   weight=sum(q.weight for q in v.groups if q.group in ids)
   P=T.inverted()@(eo.matrix_world@v.co)
   if weight>=.99999 and abs(P.z-center.z)<.14 and math.hypot(P.x,P.y)<.065:points.append(P.copy())
 finally:eo.to_mesh_clear()
 if len(points)<12:raise ValueError('Insufficient actual hand/finger wood-wrap proxy')
 V=[v.co.copy() for v in shovel.data.vertices[:16]];woodfaces=[list(p.vertices) for p in shovel.data.polygons if all(i<16 for i in p.vertices)];tree=BVHTree.FromPolygons(V,woodfaces)
 fingers=[n for n in K['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
 if len(fingers)!=40:raise ValueError('Original forty-finger source selection missing')
 finger_error=max(max(abs(rig.pose.bones[n].matrix_basis[i][j]-K['basis'][n][i][j]) for i in range(4) for j in range(4)) for n in fingers)
 transforms=[]
 for phi in (-45,0,45):
  for slide in (0,.18):
   C=derive_contact(G['l'],'l',slide,phi);source_channel=G['l']@Matrix(cal['l']['channel_hand_local']);channel=C@Matrix(cal['l']['channel_hand_local']);rad=lambda p:math.hypot(p.x,p.y)
   A=(source_channel.to_3x3().col[2]).normalized();B=(channel.to_3x3().col[2]).normalized();angleA=math.degrees(A.angle(Vector((0,0,1))));angleB=math.degrees(B.angle(Vector((0,0,1))));orbit=Matrix.Rotation(math.radians(phi),3,'Z');dist_error=0;orbit_error=0;newpoints=[]
   for P in points:
    Q=orbit@P;orbit_error=max(orbit_error,abs(tree.find_nearest(P)[3]-tree.find_nearest(Q)[3]));Q.z-=slide;newpoints.append(Q);dist_error=max(dist_error,abs(tree.find_nearest(P)[3]-tree.find_nearest(Q)[3]))
   pair_error=max(abs((points[i]-points[0]).length-(newpoints[i]-newpoints[0]).length) for i in range(1,len(points)))
   roles=role_witnesses(T,{'l':C,'r':G['r']},axes,normals)
   row={'turn_deg':phi,'slide_m':slide,'complete_derived_LH_G':mat(C),'source_wrist_radius_m':rad(G['l'].translation),'derived_wrist_radius_m':rad(C.translation),'wrist_radius_error_m':abs(rad(G['l'].translation)-rad(C.translation)),'source_channel_radius_m':rad(source_channel.translation),'derived_channel_radius_m':rad(channel.translation),'channel_radius_error_m':abs(rad(source_channel.translation)-rad(channel.translation)),'declared_axial_station_error_m':abs(C.translation.z-(G['l'].translation.z-slide)),'channel_angle_to_shaft_source_deg':angleA,'channel_angle_to_shaft_derived_deg':angleB,'channel_angle_error_deg':abs(angleA-angleB),'source_surface_proxy_count':len(points),'source_proxy_stations_m':[min(P.z for P in points),max(P.z for P in points)],'derived_proxy_stations_m':[min(P.z for P in newpoints),max(P.z for P in newpoints)],'maximum_source_fist_point_pair_distance_error_m':pair_error,'maximum_exact_wood_distance_invariance_error_m':dist_error,'source_tool_orientation_palm_roles':roles,'original_fingers_basis_error_max':finger_error}
   row['orbital_only_wood_distance_invariance_error_m']=orbit_error
   row['combined_axial_and_orbital_distance_diagnostic_only']={'error_m':dist_error,'used_as_signed_rotation_gate':False,'reason':'The discrete orbital proof compares actual source points at the same axial station. Axial sliding has separate complete-matrix, radius, station, finger-shape and candidate-contact checks; the combined BVH nearest-distance comparison is retained without claiming it proves candidate contact.'}
   row['geometric_preservation_passed']=max(row['wrist_radius_error_m'],row['channel_radius_error_m'],row['declared_axial_station_error_m'],pair_error,orbit_error)<TOLERANCE and row['channel_angle_error_deg']<.001 and finger_error<2e-6 and min(P.z for P in newpoints)>=sym['wood_axis_station_bounds_m'][0] and max(P.z for P in newpoints)<=sym['wood_axis_station_bounds_m'][1]
   transforms.append(row)
 passed=sym['passed'] and inverse_sym['passed'] and all(q['geometric_preservation_passed'] for q in transforms)
 result={'schema':'hoplite_r34_original_wood_discrete_grip_orbit_proof/1','scope':'Original source wood and analytic whole-source LH closed-grip orbital transform only. No candidate fit, wrist calibration change, animation, final pose approval or game install.','source':receipt(SOURCE),'key':receipt(KEY),'calibration':receipt(CAL),'case_declared_before_fit':receipt(CASE),'proof_script':receipt(Path(__file__).resolve()),'guard_policy_receipt':guard.policy_receipt(),'source_wood_symmetry':sym,'source_wood_inverse_symmetry':inverse_sym,'declared_contact_transform_proofs':transforms,'geometric_proof_passed':passed,'finger_count':len(fingers),'risk_controls':['K and surface calibration stay immutable; never rotate their anatomical axes or initialize NativeGuard on a turned-grip trial.','Derived G changes the entire authorized LH contact matrix; preserve legacy full-LH differences as expected declaration, never silence unrelated original checks.','Actual candidate must keep all40 finger bases/rest/scales/assets and verify the declared complete matrix, original arm bounds, frozen guard, equipment meshes and world palm roles.','Exact octagonal symmetry preserves geometry distances but not unmodeled forces, friction, anisotropic texture or a grip-transition animation.','Hand/finger-dominated source surface proxy is rigidly transformed; lowerarm-blended wrist skin is not certified by this proof.'],'scene_saved':False,'accepted':False}
 out=H/'out/wood_contact_symmetry.json'
 if out.exists():raise ValueError('Preserve fresh proof only')
 out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print('R34_WOOD_SYMMETRY',json.dumps({'out':receipt(out),'symmetry':sym,'inverse_symmetry':inverse_sym,'passed':passed,'transforms':[{'turn':q['turn_deg'],'slide':q['slide_m'],'radius_error':q['wrist_radius_error_m'],'channel_angle_error':q['channel_angle_error_deg'],'wood_distance_error':q['maximum_exact_wood_distance_invariance_error_m'],'pair_error':q['maximum_source_fist_point_pair_distance_error_m'],'roles':q['source_tool_orientation_palm_roles']} for q in transforms]}),flush=True)
 if not passed:raise ValueError('Source wholegrip geometry proof failed')
if __name__=='__main__':main()
