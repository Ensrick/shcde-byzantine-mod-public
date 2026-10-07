"""R26 read-only FK/vertical impossibility receipt; saves this reference JSON only."""
import bpy,json,math,time
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[4]
K=json.loads((REPO/"art/hoplite/review/dig_motion_r21/protected_baseline_key.json").read_text())
rig=bpy.data.objects["Shared_Humanoid_CC0_Rig"];pb=rig.pose.bones;W=rig.matrix_world.copy()
BASE={n:Matrix(m) for n,m in K["basis"].items()}
tip_local=Vector((0,0,1.3));grip=Matrix(K["hand_rel"]["l"]).translation
wrist_offset_radius=(grip-tip_local).length
source={n:(W@pb[n].matrix).translation.copy() for n in ("upperarm_l","lowerarm_l","hand_l")}
arm_sum=(source["lowerarm_l"]-source["upperarm_l"]).length+(source["hand_l"]-source["lowerarm_l"]).length
side=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0))
dep_axis=Vector((-math.sin(math.radians(-20)),math.cos(math.radians(-20)),0))
def rotate(n,axis,deg):
 M=W@pb[n].matrix;p=M.translation.copy();q=Quaternion(axis,math.radians(deg))
 pb[n].matrix=W.inverted()@(Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@M)
 bpy.context.view_layer.update()
def posed(lean,drop,forward,pro,dep):
 for n,M in BASE.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update()
 for n,share in (("pelvis",.70),("spine_01",.12),("spine_02",.10),("spine_03",.08)):
  if lean:rotate(n,side,lean*share)
 M=W@pb["pelvis"].matrix;M.translation+=Vector((0,forward,-drop));pb["pelvis"].matrix=W.inverted()@M
 bpy.context.view_layer.update()
 if dep:rotate("clavicle_l",dep_axis,dep)
 if pro:rotate("clavicle_l",Vector((0,0,1)),-pro)
 return (W@pb["upperarm_l"].matrix).translation.copy()
def minimum_dep(lean,drop,forward):
 # Protraction is a WORLD-Z rotation, so shoulder Z is exactly independent of 0..35 degrees.
 posed(lean,drop,forward,0,0)
 pivot=(W@pb["clavicle_l"].matrix).translation.copy()
 shoulder=(W@pb["upperarm_l"].matrix).translation.copy()
 v=shoulder-pivot
 # WORLD horizontal depression axis: z(theta)=pivot.z+v.z*cos(theta)+(axis x v).z*sin(theta).
 aa=v.z;bb=dep_axis.cross(v).z
 candidates=[0.0,25.0]
 extreme=math.atan2(bb,aa)
 for k in range(-2,3):
  deg=math.degrees(extreme+k*math.pi)
  if 0<=deg<=25:candidates.append(deg)
 dep=min(candidates,key=lambda deg:pivot.z+aa*math.cos(math.radians(deg))+bb*math.sin(math.radians(deg)))
 S=posed(lean,drop,forward,0,dep)
 bound=S.z-wrist_offset_radius-arm_sum
 return {"lean_deg":lean,"drop_m":drop,"forward_m":forward,"L_pro_deg":0,"L_dep_deg":dep,
         "shoulder_world":list(S),"vertical_reach_deficit_m":bound}
start=time.monotonic()
stationary=minimum_dep(0,0,0)
pro_checks=[list(posed(0,0,0,pro,stationary["L_dep_deg"])) for pro in (0,17.5,35)]
fallback=[minimum_dep(i*.25,.025,0) for i in range(25)]
best=min(fallback,key=lambda r:r["shoulder_world"][2])
forward_checks=[list(posed(best["lean_deg"],.025,f,35,best["L_dep_deg"])) for f in (-.025,0,.025)]
out={"scope":"Exact native FK at p14 checkpoint. Arbitrary rigid tool orientation is allowed for a conservative vertical necessary bound; wrists, horizontal position, collisions and right arm can only restrict further. No scene saved. Stationary torso means zero additional torso channels from p14.",
 "ground_tip_max_z_m":0,"local_blade_tip":list(tip_local),"fixed_left_socket_translation":list(grip),
 "arbitrary_orientation_max_wrist_z_m":wrist_offset_radius,"native_left_arm_length_sum_m":arm_sum,
 "stationary":{"bounds":{"lean":[0,0],"drop":[0,0],"Lpro":[0,35],"Ldep":[0,25]},"minimum":stationary,"protraction_check_shoulders":pro_checks,
 "continuous_dep_minimum":"Analytic trigonometric extrema on 0..25; world-Z protraction cannot change shoulder Z.",
 "conclusion":"Stationary torso impossible by vertical reach alone." if stationary["vertical_reach_deficit_m"]>1e-4 else "Marginal bound; do not claim impossibility."},
 "fallback":{"bounds":{"lean":[0,6],"drop":[0,.025],"forward":[-.025,.025],"Lpro":[0,35],"Ldep":[0,25]},
 "lean_grid_step_deg":.25,"rows":fallback,"minimum_on_grid":best,"forward_check_shoulders":forward_checks,
 "conclusion":"Discrete exact FK minima only; lean continuum not certified. Positive small margin is not a global infeasibility proof."},
 "seconds":time.monotonic()-start}
(HERE/"fixed_reach_bound.json").write_text(json.dumps(out,indent=2))
print("FIXED_REACH_BOUND",json.dumps({k:v for k,v in out.items() if k!="fallback"}),flush=True)
print("FALLBACK_MIN",json.dumps(best),flush=True)
