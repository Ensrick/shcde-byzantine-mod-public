"""Measure full241-key native timings instead of extrapolating three keys."""
import json
from pathlib import Path
import bpy
O=Path(__file__).resolve().parent
me=bpy.data.meshes.new('R156_dense_probe');me.from_pydata([(0,0,0)],[],[]);ob=bpy.data.objects.new('R156_dense_probe',me);bpy.context.scene.collection.objects.link(ob)
for i in range(241):
 k=ob.shape_key_add(name=str(i));k.data[0].co.x=i;k.interpolation='KEY_LINEAR'
 if i==0:ob.data.shape_keys.use_relative=False
times=[k.frame for k in ob.data.shape_keys.key_blocks];errors=[abs(t-i*10) for i,t in enumerate(times)];r={'key_times':times,'max_default_spacing_float_error':max(errors),'largest_cases':sorted([(e,i,times[i]) for i,e in enumerate(errors)],reverse=True)[:8]}
assert max(errors)<.01,('Unexpected native dense key spacing beyond float roundoff',r)
checks=[]
for source_clock in (0,155,600,1050,1200):
 ob.data.shape_keys.eval_time=source_clock*2;bpy.context.view_layer.update();x=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices[0].co.x
 assert abs(x-source_clock/5)<.001,(source_clock,x);checks.append([source_clock,x])
r['native_interpolation_checks']=checks;r['max_source_frame_roundoff']=max(errors)/20
(O/'dense_clock_probe.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('Dense native spacing measured',r['max_default_spacing_float_error'],r['largest_cases'],flush=True)
