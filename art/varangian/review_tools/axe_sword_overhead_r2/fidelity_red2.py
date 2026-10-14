"""Run the exact source equality requirement against the rejected R1 S file."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_overhead_r2';S=R/'art/varangian/review/axe_overhead_r1/candidate_s.blend';b=json.loads((O/'build_receipt.json').read_text());src=json.loads((O/'sword_native.json').read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(S)=='830605c64480aff98a5496f10b1b97c4ea243e7212795f854e5f4b5d68aec4a4';bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rows=[]
for reference in src['samples']:
 t=reference['frame']-25;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();error=max(abs(a-value) for n,m in reference['pose'].items() if n not in b['protected_local_hand_bones'] for ar,br in zip(rig.pose.bones[n].matrix,Matrix(m)) for a,value in zip(ar,br));rows.append({'source_frame':reference['frame'],'old_elapsed_frame':t,'body_matrix_error':error})
duration=(sc.frame_end-sc.frame_start)/sc.render.fps;red=max(r['body_matrix_error'] for r in rows);assert red>.01 and abs(duration-48/30)>.01
(O/'source_fidelity_regression.json').write_text(json.dumps({'rejected_candidate_sha256':sha(S),'source_sha256':b['source_sha256'],'old_result':'RED_REPRODUCED_DIFFERENT_MOTION_AND_TIMING','old_body_matrix_error_max':red,'old_seconds':duration,'required_seconds':48/30,'samples':rows,'new_candidate_sha256':b['candidate_sha256'],'green_native_checks':'native_checks.json','scope':'Native saved complete-body pose matrices at identical elapsed source times, except protected local hands/fingers. No quality inference from equality.'},indent=2));print('REJECTED_BASELINE_RED',red,duration,flush=True)
