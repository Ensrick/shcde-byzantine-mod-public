"""Distinguish source reevaluation behavior from UV-overlay effects."""
from pathlib import Path
import bpy,sys,numpy as np,json
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
sys.path[:0]=[str(HERE),str(R/'art/tools')];import pattern,gear_kit as gk
spec=json.loads((HERE/'contract.json').read_text());source=R/spec['source']
targets=list(spec['targets']);result={}
def sample():
 bpy.context.view_layer.update()
 return {n:gk.world_mesh(bpy.data.objects[n])[0] for n in targets}
first=sample()
bpy.ops.wm.open_mainfile(filepath=str(source));second=sample()
result['source_reopen']={n:float(abs(first[n]-second[n]).max()) for n in targets}
bpy.ops.wm.open_mainfile(filepath=str(source));third=sample()
result['source_reopen_again']={n:float(abs(second[n]-third[n]).max()) for n in targets}
for n in targets:bpy.data.objects[n].data.uv_layers.new(name=pattern.UV_NAME)
fourth=sample();result['blank_UV_added']={n:float(abs(third[n]-fourth[n]).max()) for n in targets}
for n in targets:bpy.data.objects[n].data.uv_layers.remove(bpy.data.objects[n].data.uv_layers[pattern.UV_NAME])
fifth=sample();result['UV_removed']={n:float(abs(third[n]-fifth[n]).max()) for n in targets}
for n in targets:bpy.data.objects[n].update_tag();bpy.data.objects[n].data.update()
sixth=sample();result['source_explicit_update']={n:float(abs(third[n]-sixth[n]).max()) for n in targets}
cal=pattern.calibrate(R/spec['original_model'],spec['crop_pixels_top_left'])
seventh=sample();result['source_calibration_append_remove']={n:float(abs(third[n]-seventh[n]).max()) for n in targets}
for n,(rows,cols,reverse) in spec['targets'].items():pattern.metric_uv(bpy.data.objects[n],rows,cols,reverse,cal)
eighth=sample();result['metric_UV_added']={n:float(abs(third[n]-eighth[n]).max()) for n in targets}
mat,shader=pattern.steel_shader(HERE/'textures')
for n in targets:
 for slot in bpy.data.objects[n].material_slots:slot.link='OBJECT';slot.material=mat
ninth=sample();result['shader_assigned']={n:float(abs(third[n]-ninth[n]).max()) for n in targets}
p=R/'art/cataphract/review/varangian_barding_r4/_work/evaluation_probe.blend'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(p));tenth=sample();result['saved_reopen']={n:float(abs(third[n]-tenth[n]).max()) for n in targets}
(R/'art/cataphract/review/varangian_barding_r4/evaluation_probe.json').write_text(json.dumps(result,indent=2))
print('## isolated evaluation probe',json.dumps(result),flush=True)
