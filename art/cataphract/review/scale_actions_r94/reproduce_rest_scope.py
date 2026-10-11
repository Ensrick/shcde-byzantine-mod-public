from pathlib import Path
import bpy,sys,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(R/'art/cataphract/candidates/right_arm_guard_r1')];import guard,controls
rec=json.loads((H/'sources.json').read_text())['death'];p=Path(rec['scene']);assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup']);found=None
for f in range(65,100):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();controls.validate(rig,setup)
 try:guard.envelope(rig)
 except ValueError as e:
  assert str(e)=='Empty/unverified chest core';pb=rig.pose.bones;found={'frame':f,'exception':str(e),'source':str(p),'sha256':rec['sha256'],'native_limb_controls_valid':True,'shoulder_world':list(rig.matrix_world@pb['upperarm_r'].head),'hip_world':list(rig.matrix_world@pb['pelvis'].head),'cause':'Rest-only envelope selects chest by world-Z interval hip.z+.08 .. shoulder.z-.015; that interval becomes invalid as the body falls horizontally. Original approved R72 also fails.'};break
assert found,'Failed baseline did not reproduce';(H/'rest_scope_regression.json').write_text(json.dumps({'status':'RED original source reproduced; rest envelope not applicable to fallen pose','reproduction':found},indent=2)+'\n');print('## standing-envelope failure reproduced on untouched R72 at',found['frame'],flush=True)
