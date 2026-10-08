"""Blender absolute-key timing precision probe, empty disposable triangle."""
import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new('Disposable triangle');me.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
o=bpy.data.objects.new('Disposable triangle',me);bpy.context.scene.collection.objects.link(o)
rows=[]
for i in range(146):
 k=o.shape_key_add(name=str(i))
 if i==0:o.data.shape_keys.use_relative=False
 rows.append(dict(index=i,frame=k.frame,ideal=i*10,error=k.frame-i*10))
(O/'key_time_probe.json').write_text(json.dumps(dict(samples=rows,max_error=max(abs(r['error']) for r in rows),frame_readonly=k.bl_rna.properties['frame'].is_readonly),indent=2)+'\n')
print('## absolute-key float precision',max(abs(r['error']) for r in rows),rows[-1],flush=True)
