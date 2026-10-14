import bpy,json,runpy,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';code=H/'reproduce_j_core.py'
try:runpy.run_path(str(code),run_name='__main__')
except AssertionError as e:
 bpy.context.preferences.filepaths.save_version=0;p=O/'failures/fit_j/failed_partial_j.blend';bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);(p.parent/'CAUSAL_REPRODUCTION.json').write_text(json.dumps({'observed_error':str(e),'partial_native_scene_sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'complete_action':False,'source_saved':False},indent=2)+'\n');print('COARSE_FIT_RED_NATIVE_PARTIAL_PRESERVED',str(e),flush=True)
else:raise AssertionError('Original failed fit unexpectedly passed')
