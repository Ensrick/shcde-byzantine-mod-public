"""Freeze failed coarse fitting; retain25mm cap and reduce geometric step size."""
import json,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/fit_j';F.mkdir(parents=True,exist_ok=False);sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
for p in [H/'fit_j.py']+[O/n for n in ['fit_j.log','fit_j.err','fit_j_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'FAILED_COARSE_GARMENT_FIT_J','failure':'Actual world displacement26.49mm exceeds predeclared25mm. No candidateJ saved.','correction':'Retain25mm cap; reduce spatial iteration step2mm→0.5mm to avoid cumulative overshoot. Exact failed native partial will be causally reproduced and saved before correction.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
s=(H/'fit_j.py').read_text();a=s.index(";F=O/'failures/build_i'");z=s.index('bpy.ops.wm.open_mainfile',a);core=s[:a]+'\n'+s[z:]
(H/'reproduce_j.py').write_text('''import bpy,json,runpy,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';code=H/'reproduce_j_core.py'
try:runpy.run_path(str(code),run_name='__main__')
except AssertionError as e:
 bpy.context.preferences.filepaths.save_version=0;p=O/'failures/fit_j/failed_partial_j.blend';bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);(p.parent/'CAUSAL_REPRODUCTION.json').write_text(json.dumps({'observed_error':str(e),'partial_native_scene_sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'complete_action':False,'source_saved':False},indent=2)+'\\n');print('COARSE_FIT_RED_NATIVE_PARTIAL_PRESERVED',str(e),flush=True)
else:raise AssertionError('Original failed fit unexpectedly passed')
''');(H/'reproduce_j_core.py').write_text(core)
s=core.replace('range(12)','range(40)').replace('out*.002','out*.0005').replace('candidate_j.blend','candidate_k.blend').replace('fitting_j.json','fitting_k.json').replace('build_receipt_j.json','build_receipt_k.json');(H/'fit_k.py').write_text(s)
for a,b in [('check_j','check_k'),('proof_j','proof_k'),('render_j','render_k'),('package_j','package_k'),('encode_j','encode_k')]:
 s=(H/(a+'.py')).read_text().replace('build_receipt_j.json','build_receipt_k.json').replace('manifest_j.json','manifest_k.json').replace('proof_j','proof_k').replace('proof_receipt_j','proof_receipt_k').replace('PHASE_VISUAL_J','PHASE_VISUAL_K').replace('frames_j','frames_k').replace('render_receipt_j','render_receipt_k').replace('video_inputs_j','video_inputs_k').replace('_j_bank_','_k_bank_').replace('media_receipt_j','media_receipt_k').replace('_{view}_j.mp4','_{view}_k.mp4').replace('video_receipt_j','video_receipt_k').replace('FAILED_PREKEY_DIAGNOSTIC_ONLY','NATIVE_PHASE_DIAGNOSTIC_PENDING_VISUAL_REVIEW');(H/(b+'.py')).write_text(s)
print('COARSE_FIT_FROZEN_PRECISE_K_READY')
