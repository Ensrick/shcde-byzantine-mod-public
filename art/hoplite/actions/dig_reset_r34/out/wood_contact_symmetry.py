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
SOURCE_SHA='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4';KEY_SHA='ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6';CASE_SHA='65cedc238276df600de60ce30feec064618eb3d68ce9015b340c332e373ce875'
OCTANTS=(-135,-90,-45,0,45,90,135,180)
TOLERANCE=2e-6

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.resolve().relative_to(REPO).as_posix(),'sha256':sha(p)}
def mat(m):return [[float(x) for x in r] for r in m]
def derive_contact(source_G,side,slide=0.0,turn_deg=0.0):
 if side not in ('l','r') or not all(math.isfinite(float(x)) for x in (slide,turn_deg)):raise ValueError('Explicit finite contact declaration required')
 if side=='r' and (slide!=0 or turn_deg not in OCTANTS):raise ValueError('RH source station fixed; only declared octant whole-grip orbit')
 if side=='l' and (turn_deg not in OCTANTS or not 0<=slide<=.18):raise ValueError('Only declared static LH octant orbit and0..18cm axial offset')
 M=Matrix.Rotation(math.radians(turn_deg),4,'Z')@Matrix(source_G);M.translation.z-=slide;return M

def verify_wood_octant_symmetry(shovel,turn_deg=45):
 if turn_deg not in OCTANTS:raise ValueError('Only the declared eight wood octants')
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
 return {'passed':True,'orbital_angle_deg':turn_deg,'maximum_vertex_bijection_error_m':max(errors),'numeric_tolerance_m':TOLERANCE,'vertex_bijection':mapping,'wood_vertex_count':16,'wood_surface_polygon_count':len(faces),'wood_materials':[{'index':i,'name':shovel.data.materials[i].name} for i in sorted({p.material_index for p in faces})],'surface_topology_and_material_invariant':mapped_equal,'wood_axis_station_bounds_m':[min(P.z for P in V),max(P.z for P in V)],'vertex_radius_bounds_m':[min(radii),max(radii)],'coverage':'Actual entire original extruded wooden octagon, including endcaps. Blade/metal are not rotationally symmetric; each declared whole source grip turns around a stationary tool.'}

def verify_wood_45_symmetry(shovel,turn_deg=45):
 """Compatible signed-45 API; generalized octant proof is separate."""
 if turn_deg not in (-45,45):raise ValueError('Signed45 compatibility API only')
 return verify_wood_octant_symmetry(shovel,turn_deg)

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
 shovel=bpy.data.objects['B3_Shovel'];octants=[verify_wood_octant_symmetry(shovel,phi) for phi in OCTANTS];sym=verify_wood_45_symmetry(shovel,45);inverse=verify_wood_45_symmetry(shovel,-45);axes={s:hand_axes(rig,s) for s in 'lr'};normals={s:cal[s]['normal_hand_local'] for s in 'lr'};T=Matrix(K['shovel']);G={s:Matrix(K['hand_rel'][s]) for s in 'lr'}
 fingers=[n for n in K['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
 if len(fingers)!=40:raise ValueError('Original forty-finger source selection missing')
 finger_error=max(max(abs(rig.pose.bones[n].matrix_basis[i][j]-K['basis'][n][i][j]) for i in range(4) for j in range(4)) for n in fingers)
 arms=bpy.data.objects['Male_Peasant_Arms'];eo=arms.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();full={s:[] for s in 'lr'};wrap={s:[] for s in 'lr'}
 try:
  for s in 'lr':
   ids={q.index for q in arms.vertex_groups if q.name=='hand_'+s or (q.name.endswith('_'+s) and q.name.startswith(('thumb','index','middle','ring','pinky')))}
   if not ids:raise ValueError('Missing source hand/finger deform selection '+s)
   center=(G[s]@Matrix(cal[s]['channel_hand_local'])).translation
   for v in me.vertices:
    if sum(q.weight for q in v.groups if q.group in ids)>=.99999:
     P=T.inverted()@(eo.matrix_world@v.co);full[s].append(P.copy())
     if abs(P.z-center.z)<.14 and math.hypot(P.x,P.y)<.065:wrap[s].append(P.copy())
   if len(full[s])<12 or len(wrap[s])<12:raise ValueError('Insufficient actual source rigid fist or wood-wrap proxy '+s)
 finally:eo.to_mesh_clear()
 V=[v.co.copy() for v in shovel.data.vertices[:16]];woodfaces=[list(p.vertices) for p in shovel.data.polygons if all(i<16 for i in p.vertices)];tree=BVHTree.FromPolygons(V,woodfaces)
 rows=[];coverage={}
 for s in 'lr':
  coverage[s]={'full_hand_finger_dominated_vertex_count':len(full[s]),'wood_wrap_proxy_vertex_count':len(wrap[s]),'full_source_fist_axial_bounds_m':[min(P.z for P in full[s]),max(P.z for P in full[s])],'source_wrap_proxy_axial_bounds_m':[min(P.z for P in wrap[s]),max(P.z for P in wrap[s])],'selection':'Evaluated original Male_Peasant_Arms vertices with summed hand/closed-finger deform weights >=.99999. Full rigid fist set untrimmed; wood-wrap subset radius<.065m and within .14m of actual source channel station. Mixed wrist/forearm skin is outside this rigid-source proof.'}
  for phi in OCTANTS:
   for slide in ((0,.18) if s=='l' else (0,)):
    C=derive_contact(G[s],s,slide,phi);channel0=G[s]@Matrix(cal[s]['channel_hand_local']);channel=C@Matrix(cal[s]['channel_hand_local']);orbit=Matrix.Rotation(math.radians(phi),3,'Z');rad=lambda p:math.hypot(p.x,p.y)
    oldangle=math.degrees(channel0.to_3x3().col[2].normalized().angle(Vector((0,0,1))));newangle=math.degrees(channel.to_3x3().col[2].normalized().angle(Vector((0,0,1))))
    moved=[];orbit_error=combined_error=0
    for P in full[s]:
     Q=orbit@P;orbit_error=max(orbit_error,abs(tree.find_nearest(P)[3]-tree.find_nearest(Q)[3]));Q.z-=slide;moved.append(Q);combined_error=max(combined_error,abs(tree.find_nearest(P)[3]-tree.find_nearest(Q)[3]))
    shape_error=max(abs((full[s][i]-full[s][0]).length-(moved[i]-moved[0]).length) for i in range(1,len(full[s])))
    contacts={q:G[q].copy() for q in 'lr'};contacts[s]=C
    row={'hand':s,'turn_deg':phi,'slide_m':slide,'complete_derived_hand_G':mat(C),'source_wrist_radius_m':rad(G[s].translation),'derived_wrist_radius_m':rad(C.translation),'wrist_radius_error_m':abs(rad(G[s].translation)-rad(C.translation)),'source_channel_radius_m':rad(channel0.translation),'derived_channel_radius_m':rad(channel.translation),'channel_radius_error_m':abs(rad(channel0.translation)-rad(channel.translation)),'declared_axial_station_error_m':abs(C.translation.z-(G[s].translation.z-slide)),'channel_angle_to_shaft_source_deg':oldangle,'channel_angle_to_shaft_derived_deg':newangle,'channel_angle_error_deg':abs(oldangle-newangle),'full_source_fist_vertex_count':len(full[s]),'source_surface_proxy_count':len(wrap[s]),'maximum_source_fist_point_pair_distance_error_m':shape_error,'orbital_only_wood_distance_invariance_error_m':orbit_error,'combined_axial_and_orbital_distance_diagnostic_only':{'error_m':combined_error,'used_as_signed_rotation_gate':False,'reason':'Signed octagonal symmetry proves stationary source wood at unchanged station. Declared axial relocation and evaluated candidate blended skin/contact remain separate; no axial BVH-distance invariant is asserted.'},'original_fingers_basis_error_max':finger_error,'source_tool_orientation_palm_roles':role_witnesses(T,contacts,axes,normals)}
    row['geometric_preservation_passed']=max(row['wrist_radius_error_m'],row['channel_radius_error_m'],row['declared_axial_station_error_m'],shape_error,orbit_error)<TOLERANCE and row['channel_angle_error_deg']<.001 and finger_error<2e-6
    if s=='r':row['RH_source_axial_station_fixed']=slide==0
    rows.append(row)
 if len(rows)!=24 or any({q['turn_deg'] for q in rows if q['hand']==s}!=set(OCTANTS) for s in 'lr'):raise ValueError('Both eight-octant fist proof coverage missing')
 passed=all(q['passed'] for q in octants) and all(q['geometric_preservation_passed'] for q in rows)
 result={'schema':'hoplite_r34_original_wood_discrete_grip_orbit_proof/3','scope':'Original stationary wood and both analytic complete source closed-fist eight-octant transforms only. No candidate fitting, calibration change, animation, final pose approval or game install.','source':receipt(SOURCE),'key':receipt(KEY),'calibration':receipt(CAL),'case_declared_before_fit':receipt(CASE),'proof_script':receipt(Path(__file__).resolve()),'guard_policy_receipt':guard.policy_receipt(),'source_wood_symmetry':sym,'source_wood_inverse_symmetry':inverse,'source_wood_octant_symmetries':octants,'source_fist_proxy_coverage':coverage,'declared_contact_transform_proofs':rows,'geometric_proof_passed':passed,'finger_count':len(fingers),'explicit_coverage':{'l':{'turn_degrees':list(OCTANTS),'slide_samples_m':[0,.18],'proof_row_count':16},'r':{'turn_degrees':list(OCTANTS),'slide_samples_m':[0],'proof_row_count':8,'source_station_fixed':True}},'risk_controls':['Original K, surface calibration, anatomical axes and NativeGuard initialization remain immutable. Never reinitialize from an orbital trial.','Declared source-derived complete matrices include rotated wrist radial direction and palm orientation; retain expected legacy differences explicitly and preserve all other checks.','Actual candidate must independently verify declared full matrices, all forty finger bases/rest/scales/assets, frozen upper-body guard, original physical limits, actual equipment/contact meshes and LH underhand/RH overhand signs.','Source rigid fist invariance is not a certificate for evaluated candidate skin influenced by lower-arm bones, grasp pressure, forces, friction, texture or temporal grip transition.','All octant permutations apply to wood only; blade/metal are not symmetric and remain stationary in this contact derivation.'],'scene_saved':False,'accepted':False}
 out=H/'out/wood_contact_symmetry.json'
 if out.exists():raise ValueError('Preserve fresh proof only')
 out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print('R34_BOTH_WOOD_PROOF',json.dumps({'out':receipt(out),'passed':passed,'coverage':coverage,'rows':[{'hand':q['hand'],'turn':q['turn_deg'],'slide':q['slide_m'],'orbital_error_m':q['orbital_only_wood_distance_invariance_error_m'],'shape_error_m':q['maximum_source_fist_point_pair_distance_error_m'],'passed':q['geometric_preservation_passed']} for q in rows]}),flush=True)
 if not passed:raise ValueError('Source signed both-grip geometry proof failed')
if __name__=='__main__':main()

