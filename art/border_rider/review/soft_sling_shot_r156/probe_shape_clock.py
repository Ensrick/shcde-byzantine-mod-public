"""Native Blender regression for twice-dense gear keys without writable frame API."""
import json
from pathlib import Path
import bpy
O=Path(__file__).resolve().parent
me=bpy.data.meshes.new('R156_clock_probe');me.from_pydata([(0,0,0)],[],[]);ob=bpy.data.objects.new('R156_clock_probe',me);bpy.context.scene.collection.objects.link(ob)
for i in range(3):
 k=ob.shape_key_add(name=str(i));k.data[0].co.x=i
 if i==0:ob.data.shape_keys.use_relative=False
assert [k.frame for k in ob.data.shape_keys.key_blocks]==[0,10,20]
for k in ob.data.shape_keys.key_blocks:k.interpolation='KEY_LINEAR'
checks=[]
for source_clock in (0,2.5,5,7.5,10):
 ob.data.shape_keys.eval_time=source_clock*2;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();x=ob.evaluated_get(dg).data.vertices[0].co.x
 assert abs(x-source_clock/5)<1e-6,(source_clock,x);checks.append([source_clock,x])
(O/'shape_clock_probe.json').write_text(json.dumps({'native_default_key_times':[0,10,20],'frame_property_read_only':bool(k.bl_rna.properties['frame'].is_readonly),'driver_mapping':'source_clock*2.0 for half-frame equipment capture','checks':checks,'scope':'New equipment absolute-key clock only; complete saved source audit still required'},indent=2)+'\n',encoding='utf-8')
print('R156 native absolute-key timing regression passed',checks,flush=True)
