"""Reopen the saved assembly and test its actual keyed cloth and native guard."""
import bpy,json,numpy as np,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51')
receipt=json.loads((H/'preview_scene.json').read_text());scene_path=Path(receipt['scene'])
assert hashlib.sha256(scene_path.read_bytes()).hexdigest()==receipt['sha256']
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'));import safe_pose
bpy.ops.wm.open_mainfile(filepath=str(scene_path));scene=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup'])
settings=json.loads((H/'physics_settings.json').read_text());cache=np.load(W/'native_physics_loop.npz')
for info in settings['garments'].values():
 for m in bpy.data.objects[info['output_object']].modifiers:m.show_viewport=m.show_render=False
checks=[]
for phase in range(33):
 scene.frame_set(phase);bpy.context.view_layer.update();guard=safe_pose.require_safe(rig,setup);errors={}
 for name,info in settings['garments'].items():
  ob=bpy.data.objects[info['output_object']];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
  q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
  assert q.shape==cache[name][phase].shape
  error=float(np.abs(q-cache[name][phase]).max());assert error<1e-6,(name,phase,error)
  errors[name]=error
 checks.append({'phase':phase,'native_guard':guard,'keyed_physics_max_coordinate_error':errors})
(H/'preview_reopen_check.json').write_text(json.dumps({'saved_scene_sha256':receipt['sha256'],'checks':checks,'status':'Saved actual assembly reproduces all native loop vertices and retains the unmodified anatomical guard at all 33 integer phases.'},indent=2))
print('## reopened assembly: all keyed cloth samples and native guard verified',flush=True)
