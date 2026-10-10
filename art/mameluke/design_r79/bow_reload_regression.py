"""Actual Blender file-reopen/cache lifecycle RED/GREEN, no save or rendering."""
from pathlib import Path
import json,sys,importlib,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
def use():
 o=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];rb.use_model(o,'bow','cavalry');return hashlib.sha256(np.array([v.co[:] for v in o.data.vertices],dtype=np.float32).tobytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);first=use();bpy.ops.wm.open_mainfile(filepath=I['source_scene'])
try:use()
except ReferenceError as e:assert 'StructRNA of type Mesh has been removed' in str(e);red=str(e)
else:raise AssertionError('Original stale-mesh lifecycle did not fail')
importlib.reload(rb);second=use();assert first==second
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);importlib.reload(rb);third=use();assert first==third
(H/'bow_reload_regression.json').write_text(json.dumps({'red':red,'green_geometry_sha256':[first,second,third],'helper':rb.__file__,'scope':'Actual bow helper and protected Mameluke native scene opened repeatedly. Fresh module cache preserves bow vertices. No scene save, shared helper edit, motion or visual-quality verdict.'},indent=2),encoding='utf-8');print('## native scene bow-cache RED/GREEN passed',flush=True)
