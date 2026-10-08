"""One true-rest LEFT frame reconstruction; exact heads/hand; diagnostic only."""
import bpy, hashlib, json, math, sys, time
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
H=Path(__file__).resolve().parent.parent; REPO=H.parents[3]; R34=H.parent/'dig_reset_r34'
sys.path[:0]=[str(R34/'reference'),str(H.parent/'dig_arm_push_r26')]
import guard_upper_body as g
import inspect_initial as inspection
import validate_cycle as checks
from arm_solver import hand_axes, wrist_decomp
SOURCE=g.SOURCE; INPUT=H/'out/blade_return_refined_GEOMETRY_FAILED.blend'
OUT=H/'out/DIAGNOSTIC_TRUE_REST_LEFT.json'; SCENE=H/'out/DIAGNOSTIC_TRUE_REST_LEFT.blend'
pins={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',INPUT:'2a6e3c8b998b4df36f1abb88eb6a5cdf7d7fd2e6ed073df90a13fc37a261a34b',Path(g.__file__):'2b20cd282bf7a82f8a4ee6b061f11cc349599fa50c9cd89e77518f14e1abeb59'}
def vv(v):return [float(x) for x in v]
def mm(M):return [vv(r) for r in M]
def signed(a,b,n):return math.atan2(n.dot(a.cross(b)),a.dot(b))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def slots():
 return {o.name:{'data':o.data.name,'materials':[m.name if m else None for m in o.data.materials],
  'raw_mesh_sha256':digest({'verts':[vv(v.co) for v in o.data.vertices],'polys':[[list(p.vertices),p.material_index] for p in o.data.polygons]})}
  for o in bpy.data.objects if o.type=='MESH'}
def crossed(a,b):
 return {tuple(a['faces'][i]) for i,j in a['tree'].overlap(b['tree']) if checks.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],[b['verts'][k] for k in b['faces'][j]])=='crossing'}
for p,d in pins.items():
 if g._sha(p)!=d:raise ValueError('Pinned input changed '+p.name)
if OUT.exists() or SCENE.exists():raise ValueError('Fresh diagnostic paths only')
t0=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.view_layer.update()
key=json.loads(g.KEY.read_bytes()); rig=bpy.data.objects[g.RIG_NAME]; guard=g.NativeGuard(rig,key)
oldcase=json.loads((R34/'case.json').read_bytes()); source_contain=inspection.source_forearm_clearance(oldcase)
source_skin=crossed(checks.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True),checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig))
u,l,h='upperarm_l','lowerarm_l','hand_l'; db=rig.data.bones; Ws=rig.matrix_world
rest={n:(Ws@db[n].matrix_local).to_3x3().normalized().copy() for n in (u,l,h)}
Sr,Er,Pr=[(Ws@db[n].head_local).copy() for n in (u,l,h)]
ar=(Er-Sr).normalized(); br=(Pr-Er).normalized(); hr=(Sr-Er).cross(Pr-Er).normalized()
Fr=Matrix((ar,hr,ar.cross(hr))).transposed(); hinge_rest=signed(ar,br,hr)
true_hinge_local=rest[u].inverted()@hr
legacy_h=Vector((0,0,1));legacy_h=(legacy_h-ar*legacy_h.dot(ar)).normalized()
rest_plane_offset=math.degrees(hr.angle(legacy_h)); axes=hand_axes(rig,'l')
bpy.ops.wm.open_mainfile(filepath=str(INPUT));bpy.context.view_layer.update()
rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy()
BASE={n:p.matrix_basis.copy() for n,p in pb.items()};WORLD={n:(W@p.matrix).copy() for n,p in pb.items()}
PROPS={n:o.matrix_world.copy() for n,o in bpy.data.objects.items() if o.type!='ARMATURE'}; production_slots=slots()
S,E,P=[WORLD[n].translation.copy() for n in (u,l,h)];Mh=WORLD[h].copy(); a=(E-S).normalized(); b=(P-E).normalized(); hp=(S-E).cross(P-E).normalized()
Fp=Matrix((a,hp,a.cross(hp))).transposed(); target_flex=signed(a,b,hp); delta=target_flex-hinge_rest
def geom():
 coat=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig)
 rows={}
 for side in 'lr':
  skin=checks.evaluated_triangles(['Male_Peasant_Arms'],rig,side,distal=True)
  arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()],rig,side,distal=True)
  rows[side]={'new_cuirass_skin_faces':[list(q) for q in sorted(crossed(skin,coat)-(source_skin if side=='l' else set()))],
   'cuirass':checks.overlap_report(arm,coat)['narrow_phase'],'shield':checks.overlap_report(arm,shield)['narrow_phase']}
 return {'arms':rows,'forearm_containment':inspection.candidate_forearm_clearance(oldcase,source_contain)}
def anatomy():
 true_axis=((W@pb[u].matrix).to_3x3()@true_hinge_local).normalized()
 return {'actual_true_rest_hinge_world':vv(true_axis),'true_rest_hinge_to_current_geometric_plane_deg':math.degrees(true_axis.angle(hp)),
  'actual_geometric_signed_flex_about_true_rest_hinge_deg':math.degrees(signed((W@pb[l].matrix).translation-(W@pb[u].matrix).translation,(W@pb[h].matrix).translation-(W@pb[l].matrix).translation,true_axis)),
  'physical_wrist':wrist_decomp('l',S,(W@pb[l].matrix).translation,Mh.translation,Mh.to_3x3(),axes)}
before={'old_guard':guard.audit(rig),'independent_true_rest_anatomy':anatomy(),'geometry':geom()}
Ru=Fp@Fr.transposed()@rest[u]
Rl0=Quaternion(hp,delta).to_matrix()@Ru@rest[u].inverted()@rest[l]
if (Rl0@(rest[l].inverted()@br)).normalized().angle(b)>2e-5:raise ValueError('Analytic rest-plane lower direction mismatch')
def set_world(n,R,position):
 M=R.to_4x4();M.translation=position;pb[n].matrix=W.inverted()@M;bpy.context.view_layer.update()
set_world(u,Ru,S);set_world(l,Rl0,E);pb[h].matrix_basis=Matrix();bpy.context.view_layer.update()
fa=((W@pb[h].matrix).translation-(W@pb[l].matrix).translation).normalized()
q=(Mh.to_3x3()@(W@pb[h].matrix).to_3x3().inverted()).to_quaternion().normalized()
projection=Vector((q.x,q.y,q.z)).dot(fa);total=(2*math.atan2(projection,q.w)+math.pi)%(2*math.pi)-math.pi
set_world(l,Quaternion(fa,total*.5).to_matrix()@Rl0,E);pb[h].matrix=W.inverted()@Mh;bpy.context.view_layer.update()
after={'old_guard':guard.audit(rig),'independent_true_rest_anatomy':anatomy(),'geometry':geom()}
errors={n:checks.matrix_error(W@pb[n].matrix,M) for n,M in WORLD.items() if n not in (u,l)}
protected_basis={n:checks.matrix_error(pb[n].matrix_basis,M)[2] for n,M in BASE.items() if n not in (u,l,h)}
head_errors={n:(W@pb[n].matrix).translation.__sub__(M.translation).length for n,M in WORLD.items()}
prop_error={n:checks.matrix_error(bpy.data.objects[n].matrix_world,M) for n,M in PROPS.items()}
if max(max(q) for q in errors.values())>2e-4 or max(protected_basis.values())>2e-5 or max(head_errors.values())>2e-5 or any(max(q)>2e-4 for q in prop_error.values()) or slots()!=production_slots:raise ValueError('Protected source/prop/head/full-hand changed')
if max(pb[n].matrix_basis.translation.length for n in (u,l,h))>2e-5:raise ValueError('Rest/bone local translation changed')
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SCENE),compress=True)
for p,d in pins.items():
 if g._sha(p)!=d:raise ValueError('Historical input changed')
result={'schema':'hoplite_true_rest_left_native_diagnostic/1','status':'DIAGNOSTIC_ONLY_NOT_CANDIDATE_NOT_ACCEPTANCE',
 'scope':'One exactS/E/W and fullLH hand target. Only upperarm_l/lowerarm_l/hand_l basis rotations rebuilt from native-rest arm plane. Guard unchanged; all refusals retained. No fit grid.',
 'inputs':[g._receipt(p) for p in pins],'script':g._receipt(Path(__file__)),'scene':g._receipt(SCENE),'elapsed_s':time.monotonic()-t0,
 'rest_frame':{'a_r':vv(ar),'h_r':vv(hr),'Fr':mm(Fr),'true_hinge_upper_local':vv(true_hinge_local),'legacy_world_Z_plane_difference_deg':rest_plane_offset,'signed_native_rest_flex_deg':math.degrees(hinge_rest)},
 'reconstruction':{'S':vv(S),'E':vv(E),'W':vv(P),'Fp':mm(Fp),'signed_target_flex_deg':math.degrees(target_flex),'native_lower_hinge_increment_deg':math.degrees(delta),
  'projected_total_hand_residual_twist_deg':math.degrees(total),'forearm_shared_turn_deg':math.degrees(total*.5),
  'formula':'Ru=Fp*Fr.T*Ru_rest; Rl0=Rot(hp,targetSignedFlex-restSignedFlex)*Ru*Ru_rest^-1*Rl_rest; project full hand residual about actual forearm, apply half to lowerarm, solve complete hand matrix exactly'},
 'before':before,'after':after,'protected_bone_world_errors':errors,'protected_bone_basis_errors':protected_basis,'all_bone_head_position_errors_m':head_errors,'prop_world_errors':prop_error,
 'production_source_mesh_slots':production_slots,'production_source_mesh_slots_unchanged':True,'full_basis':{n:mm(p.matrix_basis) for n,p in pb.items()}}
OUT.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('TRUE_REST_LEFT_DONE',json.dumps({'scene':g._receipt(SCENE),'report':g._receipt(OUT),'old_guard_pass':after['old_guard']['passed'],
 'old_guard_failures':after['old_guard']['failures'],'true_rest_hinge_plane_error_deg':after['independent_true_rest_anatomy']['true_rest_hinge_to_current_geometric_plane_deg'],
 'geometry':after['geometry']['arms'],'native_hinge_increment_deg':math.degrees(delta),'shared_turn_deg':math.degrees(total*.5)}),flush=True)
