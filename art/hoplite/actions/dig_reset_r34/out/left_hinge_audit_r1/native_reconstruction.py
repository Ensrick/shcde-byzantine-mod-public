"""Pure frame reconstruction math; does not apply or save a proposed pose."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
OUT=Path(__file__).resolve().parent;H=OUT.parent.parent
sys.path.insert(0,str(H/'reference'))
import guard_upper_body as g
from arm_solver import ArmSolver
K=json.loads(g.KEY.read_text(encoding='utf-8'))
rig=bpy.data.objects[g.RIG_NAME];guard=g.NativeGuard(rig,K)
solver=ArmSolver(rig,K,bounds={'l':{'supination':(-65,95)}})
W=rig.matrix_world.copy()
R={n:(W@rig.data.bones[n].matrix_local).copy() for n in ('upperarm_l','lowerarm_l','hand_l')}
Sr,Er,Pr=[R[n].translation for n in R]
ur,ar=(Er-Sr).normalized(),(Pr-Er).normalized()
# The original bind geometry actually has a nonstraight arm. Its signed hinge
# is the plane normal of those protected bind joint heads, not arbitrary Z.
hr=(Sr-Er).cross(Pr-Er).normalized()
legacy=Vector((0,0,1));legacy-=ur*legacy.dot(ur);legacy.normalize()
Fr=Matrix((ur,hr,ur.cross(hr))).transposed()
def vv(v):return [float(x) for x in v]
def mm(M):return [vv(r) for r in M]
def signed(a,b,h):return math.atan2(h.dot(a.cross(b)),a.dot(b))
def rotationdiff(A,B):
 q=A.to_quaternion().rotation_difference(B.to_quaternion()).normalized()
 return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))
def theory(label,rig):
 W=rig.matrix_world;pb=rig.pose.bones
 U,L,G=[W@pb[n].matrix for n in R]
 S,E,P=[M.translation for M in (U,L,G)]
 u,a=(E-S).normalized(),(P-E).normalized()
 hp=(S-E).cross(P-E).normalized()
 Fp=Matrix((u,hp,u.cross(hp))).transposed()
 D=Fp@Fr.inverted()
 upper=D@R['upperarm_l'].to_3x3()
 delta=signed(D@ar,a,hp)
 B=Matrix.Rotation(delta,3,hp)
 lower_without_twist=B@D@R['lowerarm_l'].to_3x3()
 hand_without_twist=B@D@R['hand_l'].to_3x3()
 q=(G.to_3x3()@hand_without_twist.inverted()).to_quaternion()
 twist=2*math.atan2(Vector((q.x,q.y,q.z)).dot(a),q.w)
 twist=(twist+math.pi)%(2*math.pi)-math.pi
 half=twist*.5
 lower_with_half=Matrix.Rotation(half,3,a)@lower_without_twist
 return {'label':label,'correct_native_rest_hinge_local_upper':vv(R['upperarm_l'].to_3x3().inverted()@hr),
   'correct_native_rest_hinge_local_lower':vv(R['lowerarm_l'].to_3x3().inverted()@hr),
   'signed_rest_flexion_deg':math.degrees(signed(ur,ar,hr)),
   'signed_target_flexion_deg':math.degrees(signed(u,a,hp)),
   'native_hinge_only_delta_from_bind_deg':math.degrees(delta),
   'upper_orientation_difference_from_saved_deg':rotationdiff(U.to_3x3(),upper),
   'existing_saved_lowerarm_axial_deg':guard.measure(rig)['arms']['l']['native_lowerarm_axial_deg'],
   'theoretical_total_hand_residual_axial_deg':math.degrees(twist),
   'theoretical_half_share_deg':math.degrees(half),
   'theoretical_upper_world_rotation':mm(upper),
   'theoretical_lower_world_rotation_no_twist':mm(lower_without_twist),
   'theoretical_lower_world_rotation_with_half_share':mm(lower_with_half),
   'target_heads_held_math_only':{'S':vv(S),'E':vv(E),'W':vv(P)},
   'actual_pose_applied':False,'candidate_guard_or_mesh_pass_claimed':False}
scene=H/'out/initial_pose_v4.blend';pins={p:g._sha(p) for p in (g.SOURCE,g.KEY,Path(g.__file__),g.HELPERS/'arm_solver.py',scene,OUT/'audit.json')}
rows=[theory('protected_p14_math_comparison',rig)]
bpy.ops.wm.open_mainfile(filepath=str(scene));rows.append(theory('rejected_v4_math_comparison',bpy.data.objects[g.RIG_NAME]))
for p,d in pins.items():
 if g._sha(p)!=d:raise ValueError('Pinned input changed '+p.name)
out=OUT/'native_reconstruction.json'
if out.exists():raise ValueError('Fresh math report required')
out.write_text(json.dumps({'scope':'DIAGNOSTIC_NOT_ACCEPTANCE. Native-rest frame math only; no target fitting, no applied proposed pose, no policy/caps/baseline mutation.',
 'inputs':[g._receipt(p) for p in pins],'script':g._receipt(Path(__file__)),
 'rest_hinge_world':vv(hr),'legacy_projected_world_Z_hinge':vv(legacy),
 'legacy_hinge_error_to_original_rest_plane_deg':math.degrees(hr.angle(legacy)),
 'rest_arm_is_already_flexed_deg':math.degrees(ur.angle(ar)),
 'poses':rows,'scene_saved':False},indent=2)+'\n',encoding='utf-8',newline='\n')
print('NATIVE_HINGE_MATH',json.dumps({'out':g._receipt(out),'summary':[{k:v for k,v in r.items() if 'rotation' not in k} for r in rows]}),flush=True)
