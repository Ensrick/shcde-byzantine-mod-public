"""Test Blender subdivision preserves all original targets and initial clearance."""
import bpy,json,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path[:0]=[str(here),str(here.parents[2]/'tools')]
import gear_kit as gk
from refine_collar_patch import refine_patch
folder=Path(bpy.data.filepath).parent
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];record=refine_patch(cloth)
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
rest=cloth.data.shape_keys.key_blocks['Fixed connected fabric rest'];v=np.array([tuple(p.co) for p in rest.data])
mesh=cloth.data.copy();ob=bpy.data.objects.new('R14 refined initial shell proof',mesh);bpy.context.scene.collection.objects.link(ob);ob.shape_key_clear();ob.hide_render=True
mesh.vertices.foreach_set('co',v.ravel());mesh.update();shell=ob.modifiers.new('Actual2mm shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
bpy.context.view_layer.update();tree=gk.world_bvh(ob)
protected=[x for x in bpy.context.scene.objects if x.type=='MESH' and (not x.hide_render or x.name=='R14 thin helmet guard') and x.name not in ['Lord_R11_Continuous_Cloak','Lord_R14_Unified_Native_Cloth']]
hits={x.name:len(tree.overlap(gk.world_bvh(x))) for x in protected if len(x.data.vertices)};hits={n:k for n,k in hits.items() if k}
record.update(initial2mm_shell_contacts=hits,pass_input=not hits)
(folder/'refined_patch_preflight.json').write_text(json.dumps(record,indent=2));assert not hits
print('## Refined initial patch and original keys PASS',json.dumps(record),flush=True)
