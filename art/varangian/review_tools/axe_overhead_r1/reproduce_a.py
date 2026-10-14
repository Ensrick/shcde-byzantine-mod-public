"""Freeze exact failed first trial, then reproduce its unsaved failing pose without repair."""
import bpy,json,sys,shutil,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';D=O/'failures/build_a';D.mkdir(parents=True)
paths=[H/n for n in ['build_a.py','arm_fk.py','migrate_b.py','rigid_grip.py','grip_proxy.py','stance.py','limb_fk.py']]+[O/n for n in ['build_a.log','build_a.err','build_a_worker.json']]
for p in paths:shutil.copy2(p,D/p.name)
ns={'__file__':str(H/'build_a.py'),'__name__':'__main__'}
try:exec(compile((H/'build_a.py').read_text(),str(H/'build_a.py'),'exec'),ns)
except ValueError as e:
 assert 'unsafe authoring request' in str(e),str(e);bpy.context.preferences.filepaths.save_version=0;p=D/'failed_partial_a.blend';bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);r={'state':'FAILED_PARTIAL_A_REPRODUCED','error':str(e),'frame':ns.get('t'),'rows':ns.get('rows'),'failures':ns.get('fail'),'draft_key_count':len(ns.get('keys',{})),'partial_scene':p.relative_to(R).as_posix(),'partial_scene_sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'source_files':{p.relative_to(R).as_posix():hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in paths},'limits':'Exact old helper execution; no repair or widened limits. Original failed trial saved no scene; this is a fresh causal reproduction.'};(D/'FAILURE_RECEIPT.json').write_text(json.dumps(r,indent=2)+'\n');print('FAILED_A_FROZEN_REPRODUCED',ns.get('t'),len(ns.get('fail',[])),flush=True)
else:raise AssertionError('Old failed path unexpectedly passed')
