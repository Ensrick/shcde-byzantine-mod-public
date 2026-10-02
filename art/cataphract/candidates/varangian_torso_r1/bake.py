"""Build and bake the separate native-cloak candidate, without source changes."""
import sys,json,hashlib,os
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from candidate_scene import build,show,OUT
from native_cloak import NativeCloak
p,armor,torso,cfg,fit,protected,poses=build()
(OUT/'_work/native_job_pid.json').write_text(json.dumps({'pid':os.getpid(),'script':str(Path(__file__).resolve())}))
native=NativeCloak(p,armor,torso,show,OUT)
if '--no-collisions' in sys.argv:
 native.cloth.collision_settings.use_collision=False;native.cloth.collision_settings.use_self_collision=False
 native.report['diagnostic']='No-collision ablation; not a review candidate'
 native.report['self_collision']=False
bpy.context.scene.render.fps=20;bpy.context.scene.use_gravity=True
bpy.context.scene.gravity=(0,0,-9.81);bpy.context.scene.frame_start=1
bpy.context.scene.frame_end=1+36*(native.report['settle_cycles']+1)
native.cloth.point_cache.frame_end=bpy.context.scene.frame_end
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/cataphract_varangian_native_cloak_LIVE.blend'))
report=native.bake()
# Preservation covers actual original vertex positions and all twelve full-body
# pose bases. The arm Mask only hides covered upper-arm underlayers.
for phase in range(1,13):
 native.display(phase)
 assert np.array_equal(poses[phase-1],np.array([list(map(list,b.matrix_basis)) for b in p.st.sc.rig.pose.bones])),phase
 for name,value in protected.items():
  ob=bpy.data.objects[name]
  assert hashlib.sha256(np.array([list(v.co) for v in ob.data.vertices],dtype=np.float64).tobytes()).hexdigest()==value,name
native.display(1)
(OUT/'fit_report.json').write_text(json.dumps(fit,indent=2))
(OUT/'preservation.json').write_text(json.dumps({'protected_geometry':protected,'rider_pose_drift':0,'phases':12,'coverage':'mace resting idle only'},indent=2))
np.savez_compressed(OUT/'_work/protected_poses.npz',poses=poses)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/cataphract_varangian_native_cloak.blend'))
print('## saved native-cloak candidate',flush=True)
