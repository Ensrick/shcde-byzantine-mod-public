"""Read native absolute-key spacing in Blender 4.4, no unit/model mutation."""
import bpy
me=bpy.data.meshes.new('R149_Clock_Probe');me.from_pydata([(0,0,0)],[],[]);ob=bpy.data.objects.new('R149_Clock_Probe',me);bpy.context.scene.collection.objects.link(ob)
for i in range(241):
    key=ob.shape_key_add(name=str(i))
    if i==0:ob.data.shape_keys.use_relative=False
    if i%60==0:print('## R149 KEY',i,key.frame,'eval',ob.data.shape_keys.eval_time,flush=True)
bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.shape_key_retime()
print('## R149 RETIMED MAX ERROR',max(abs(k.frame-i*10) for i,k in enumerate(ob.data.shape_keys.key_blocks)),flush=True)
