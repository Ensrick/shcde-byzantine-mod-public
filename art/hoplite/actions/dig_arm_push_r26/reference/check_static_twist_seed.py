"""Read-only saved-C exact-target twist branch reconstruction; no scene saved."""
import bpy,json,math,sys,time
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=HERE.parents[4]
sys.path.insert(0,str(ACTION))
from arm_solver import ArmSolver
K=json.loads((REPO/"art/hoplite/review/dig_motion_r21/protected_baseline_key.json").read_text())
rig=bpy.data.objects["Shared_Humanoid_CC0_Rig"];pb=rig.pose.bones;W=rig.matrix_world.copy()
solver=ArmSolver(rig,K);scene=bpy.context.scene;start=time.monotonic();rows=[]
names=("upperarm_l","lowerarm_l","hand_l","clavicle_l")
def difference(a,b):
 q=(a.to_quaternion()@b.to_quaternion().inverted()).normalized()
 return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))
for frame in (12,88):
 scene.frame_set(frame);bpy.context.view_layer.update()
 native={n:(W@pb[n].matrix).copy() for n in names}
 basis={n:pb[n].matrix_basis.copy() for n in names}
 Mh=native["hand_l"].copy();E=native["lowerarm_l"].translation.copy()
 tests=[];wrapped=None
 for offset in (None,2*math.pi,-2*math.pi):
  for n,M in basis.items():pb[n].matrix_basis=M
  bpy.context.view_layer.update()
  seed=None if offset is None else wrapped+offset
  solver.previous_applied_twist={} if seed is None else {"l":seed}
  try:
   solver.apply("l",Mh,E)
   if offset is None:wrapped=solver.previous_applied_twist.get("l")
   actual={n:W@pb[n].matrix for n in names}
   tests.append({"seed_total_twist_rad":seed,"applied_total_twist_rad":solver.previous_applied_twist.get("l"),
                 "world_rotation_difference_deg":{n:difference(actual[n],native[n]) for n in names},
                 "head_position_difference_m":{n:(actual[n].translation-native[n].translation).length for n in names}})
  except Exception as ex:tests.append({"seed_total_twist_rad":seed,"error":str(ex)})
 rows.append({"frame":frame,"actual_left_hand_matrix":[list(v) for v in Mh],"actual_left_elbow":list(E),
              "native_lowerarm_world_matrix":[list(v) for v in native["lowerarm_l"]],
              "native_clavicle_world_matrix":[list(v) for v in native["clavicle_l"]],"tests":tests})
out={"scope":"Exact actual C hand matrix and elbow re-applied without solving. Native scene stays unsaved. Testing wrapped total half-twist seed and plus/minus one full turn, original solver unchanged.","scene":bpy.data.filepath,"frames":rows,"seconds":time.monotonic()-start}
(HERE/"check_static_twist_seed.json").write_text(json.dumps(out,indent=2))
for row in rows:print("TWIST_SEED_CHECK",json.dumps({"frame":row["frame"],"tests":row["tests"]}),flush=True)
