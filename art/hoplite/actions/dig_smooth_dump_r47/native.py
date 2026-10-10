"""Original immutable calibration, reopening R43 AJ without source mutation."""
import json,math,sys,hashlib
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];A=H.parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(A/'dig_complete_r36_motion/reference'))
from native_both_arm_solver import NativeBothArmSolver as Original,ArmFitError
class Solver(Original):
 def _physical(self,s,S,E,M,pred):
  reasons,metrics=super()._physical(s,S,E,M,pred)
  dot=(M.to_3x3()@self.axes[s][0]).normalized().dot((M.translation-E).normalized())
  metrics['positive_wrist_dot']=dot
  if dot<math.cos(math.radians(30)):reasons.append('positive_wrist_direction_cone')
  return reasons,metrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mat(M):return [list(r) for r in M]
def init(dt=1/60):
 bpy.ops.wm.open_mainfile(filepath=str(A/'dig_r20/out/key/p14.blend'));bpy.context.scene.frame_set(16)
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 solver=Solver(rig,json.loads((ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json').read_bytes()),continuity={'dt':dt},clearance=lambda s,S,E,W:{'elbow_below_shoulder':S.z-E.z-.02})
 fingers={b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('thumb','index','middle','ring','pinky'))}
 bpy.ops.wm.open_mainfile(filepath=str(A/'dig_dgrip_reset_r43/out/fresh_end_grip_aj.blend'))
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];solver.bind(rig)
 return solver,rig,fingers
def assign(rig,n,M):
 W=rig.matrix_world;bone=rig.data.bones[n];pb=rig.pose.bones
 pb[n].matrix_basis=bone.convert_local_to_pose(W.inverted()@M,bone.matrix_local,parent_matrix=pb[bone.parent.name].matrix if bone.parent else Matrix(),parent_matrix_local=bone.parent.matrix_local if bone.parent else Matrix(),invert=True)
 bpy.context.view_layer.update()
def orbit(solver,s,M,guide,angles):
 S=solver._shoulder(s);O,r,axis=solver._circle(s,S,M.translation)
 v=Vector(guide)-O;v=(v-axis*v.dot(axis)).normalized();w=axis.cross(v).normalized()
 rows=[]
 for theta in angles:
  E=O+r*(v*math.cos(math.radians(theta))+w*math.sin(math.radians(theta)))
  p=solver._predict(s,S,E,M);reasons,metrics=solver._physical(s,S,E,M,p)
  if E.z>S.z-.02:reasons.append('raised_elbow')
  rows.append((reasons,E,metrics,theta))
 return rows
