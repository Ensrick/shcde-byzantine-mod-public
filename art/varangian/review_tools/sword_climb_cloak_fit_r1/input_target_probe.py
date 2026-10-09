"""Actual native skinned input versus the requested fitted world points."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
setup=json.loads((OUT/'climb_setup.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(OUT/'Native_Cloth_Setup_R1.blend'),load_ui=False);bpy.context.scene.frame_set(0);rows=[]
for entry in setup['source_cloth']:
 o=bpy.data.objects[entry['name']]
 for m in o.modifiers:
  if m.type in ('CLOTH','SOLIDIFY'):m.show_viewport=False
 bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();errors=[((e.matrix_world@v.co)-Vector(p)).length for v,p in zip(me.vertices,entry['points'])];e.to_mesh_clear();rows.append(dict(garment=o.name,maximum_world_error_m=max(errors),worst_index=errors.index(max(errors))))
record('input_target_probe.json',dict(rows=rows));print('SKINNED_INPUT_TARGET',rows,flush=True)
